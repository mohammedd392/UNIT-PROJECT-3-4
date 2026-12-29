import json
from datetime import datetime
from decimal import Decimal
from urllib.error import HTTPError, URLError

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from ..payments.gateway import refund_moyasar_payment
from ..payments.models import Payment
from ..spaces.models import Space
from ..reviews.views import space_review_context
from .forms import BookingForm
from .models import Booking, BookingCheckIn
from .utils import upcoming_booking_times


@login_required
@transaction.atomic
def booking_create(request, pk):
    space = get_object_or_404(Space, pk=pk, is_published=True)
    if space.owner_id == request.user.id:
        messages.info(request, "You cannot book a space that you own.")
        return redirect(space.get_absolute_url())
    if request.method == "GET":
        selected_date = parse_date(request.GET.get("date", ""))
        destination = space.get_absolute_url()
        if selected_date:
            destination = f"{destination}?date={selected_date.isoformat()}"
        return redirect(destination)

    form = BookingForm(request.POST, space=space)
    if not form.is_valid():
        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)
        selected_date = parse_date(request.POST.get("date", ""))
        destination = space.get_absolute_url()
        if selected_date:
            destination = f"{destination}?date={selected_date.isoformat()}"
        return redirect(destination)

    booking = form.save(commit=False)
    booking.space = space
    booking.organizer = request.user
    # Use the published venue capacity as the booking's attendee count.
    if space.capacity is not None:
        booking.attendees = space.capacity
    booking.save()
    Payment.objects.create(booking=booking, amount=booking.estimated_cost)
    messages.info(
        request, "Complete the payment to send your request for the host's approval."
    )
    return redirect("payments:payment_checkout", booking_id=booking.pk)


def booking_window(booking):
    return tuple(
        timezone.make_aware(datetime.combine(booking.date, t))
        for t in (booking.start_time, booking.end_time)
    )


def confirmed(booking):
    return (booking.status == Booking.Status.APPROVED
            and hasattr(booking, "payment")
            and booking.payment.status == Payment.Status.PAID)


def organizer_booking(user, pk):
    return get_object_or_404(
        Booking.objects.select_related("space", "payment", "check_in"),
        pk=pk, organizer=user,
    )


def clock_data(booking):
    start, end = booking_window(booking)
    entry = getattr(booking, "check_in", None)
    return {
        "start": start, "end": end, "now": timezone.now(),
        "entered": entry.entered_at if entry else None,
        "active": confirmed(booking),
    }


@login_required
def booking_detail(request, pk):
    booking = organizer_booking(request.user, pk)
    return render(request, "spaces/detail.html", {
        "reservation": booking, "space": booking.space,
        "photos": booking.space.photos.all(), "clock": clock_data(booking),
        **space_review_context(booking.space, request.user),
    })


@login_required
def booking_clock(request, pk):
    response = JsonResponse(clock_data(organizer_booking(request.user, pk)))
    response["Cache-Control"] = "private, no-store"
    return response


@login_required
@require_POST
@transaction.atomic
def booking_check_in(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_for_update().select_related("space"),
        pk=pk, space__owner=request.user,
    )
    start, end = booking_window(booking)
    now = timezone.now()
    if not confirmed(booking) or not start <= now < end:
        messages.error(request, "Check-in requires a paid, approved booking during its scheduled time.")
    else:
        BookingCheckIn.objects.get_or_create(booking=booking, defaults={"entered_at": now})
    return redirect("bookings:owner_bookings")


@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(organizer=request.user).select_related(
        "space", "space__owner"
    ).order_by("-created_at", "-pk")
    payments = {
        payment.booking_id: payment
        for payment in Payment.objects.filter(booking__in=bookings)
    }
    for booking in bookings:
        if booking.status == Booking.Status.APPROVED and booking.pk not in payments:
            payments[booking.pk] = Payment.objects.create(
                booking=booking, amount=booking.estimated_cost
            )
        booking.payment_record = payments.get(booking.pk)
    return render(request, "bookings/my_bookings.html", {"bookings": bookings})


@login_required
def owner_bookings(request):
    bookings = (
        Booking.objects.filter(space__owner=request.user)
        .select_related("space", "organizer", "check_in", "payment")
        .order_by("-created_at", "-pk")
    )
    selected_space = None
    space_id = request.GET.get("space", "")
    if space_id:
        if not space_id.isascii() or not space_id.isdecimal() or len(space_id) > 18:
            return HttpResponseBadRequest("Invalid space.")
        selected_space = get_object_or_404(Space, pk=int(space_id), owner=request.user)
        bookings = bookings.filter(space=selected_space)
    upcoming = request.GET.get("upcoming") == "1"
    if upcoming:
        bookings = bookings.filter(
            upcoming_booking_times(),
            status=Booking.Status.APPROVED,
            payment__status=Payment.Status.PAID,
        )
    status = request.GET.get("status", "")
    if status in dict(Booking.Status.choices):
        bookings = bookings.filter(status=status)
    now = timezone.now()
    for booking in bookings:
        booking.payment_record = getattr(booking, "payment", None)
        start, end = booking_window(booking)
        booking.can_check_in = confirmed(booking) and start <= now < end
    return render(
        request,
        "bookings/owner_bookings.html",
        {
            "bookings": bookings,
            "statuses": Booking.Status.choices,
            "selected_space": selected_space,
            "upcoming": upcoming,
            "selected_status": status,
        },
    )


@login_required
@require_POST
@transaction.atomic
def booking_decision(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("space"), pk=pk, space__owner=request.user
    )
    action = request.POST.get("action")
    if booking.status != Booking.Status.PENDING:
        messages.error(request, "This request has already been processed.")
        return redirect("bookings:owner_bookings")
    payment = Payment.objects.filter(booking=booking).first()
    if not payment or payment.status not in {Payment.Status.PAID, Payment.Status.PARTIAL}:
        messages.info(
            request,
            "The customer must complete payment before you can review this request.",
        )
        return redirect("bookings:owner_bookings")
    if action == "approve":
        conflict = (
            Booking.objects.filter(
                space=booking.space,
                date=booking.date,
                status=Booking.Status.APPROVED,
                start_time__lt=booking.end_time,
                end_time__gt=booking.start_time,
            )
            .exclude(pk=booking.pk)
            .exists()
        )
        if conflict:
            messages.error(request, "This request overlaps with another approved booking.")
            return redirect("bookings:owner_bookings")
        booking.status = Booking.Status.APPROVED
        booking.rejection_reason = ""
        booking.save(update_fields=["status", "rejection_reason"])
        messages.success(request, "The booking request has been approved.")
    elif action == "reject":
        if not payment.transaction_reference:
            messages.error(
                request,
                "This payment has no Moyasar reference, so the request cannot be rejected automatically.",
            )
            return redirect("bookings:owner_bookings")
        try:
            if not settings.MOYASAR_SECRET_KEY:
                raise ValueError("Moyasar secret key is not configured.")
            gateway_refund = refund_moyasar_payment(
                payment.transaction_reference,
                int((payment.remaining_refundable * Decimal("100")).quantize(Decimal("1"))),
                int((payment.amount * Decimal("100")).quantize(Decimal("1"))),
            )
        except (
            HTTPError,
            URLError,
            TimeoutError,
            OSError,
            ValueError,
            json.JSONDecodeError,
        ):
            messages.error(
                request,
                "Moyasar could not confirm the refund. The request remains pending; retry after checking the transaction.",
            )
            return redirect("bookings:owner_bookings")
        if int(gateway_refund.get("refunded", 0)) < int(
            (payment.amount * Decimal("100")).quantize(Decimal("1"))
        ):
            messages.error(
                request,
                "Moyasar has not confirmed the full refund. The request remains pending.",
            )
            return redirect("bookings:owner_bookings")
        booking.status = Booking.Status.REJECTED
        booking.rejection_reason = request.POST.get("reason", "").strip()[:250]
        booking.save(update_fields=["status", "rejection_reason"])
        payment.refunded_amount = payment.amount
        payment.status = Payment.Status.REFUNDED
        payment.save(update_fields=["refunded_amount", "status", "updated_at"])
        messages.success(
            request,
            "The request was declined and the customer was refunded through Moyasar.",
        )
    else:
        messages.error(request, "Unknown action.")
    return redirect("bookings:owner_bookings")


@login_required
@require_POST
@transaction.atomic
def booking_cancel(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("space"), pk=pk, organizer=request.user
    )
    payment = Payment.objects.filter(booking=booking).first()
    if payment and payment.status in {Payment.Status.PAID, Payment.Status.PARTIAL}:
        messages.info(
            request,
            "This booking has a payment record. Use its payment details to request a refund.",
        )
        return redirect("payments:payment_detail", payment_id=payment.pk)
    if booking.status not in [Booking.Status.PENDING, Booking.Status.APPROVED]:
        messages.error(request, "This request cannot be cancelled in its current state.")
    else:
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        if payment and payment.status == Payment.Status.UNPAID:
            payment.status = Payment.Status.CANCELLED
            payment.save(update_fields=["status", "updated_at"])
        messages.success(request, "The booking has been cancelled.")
    return redirect("bookings:my_bookings")


