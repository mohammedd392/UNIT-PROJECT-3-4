from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.utils import timezone

from ..payments.models import Payment
from ..spaces.models import Space
from ..spaces.moderation import can_review
from .models import Booking


@login_required
@require_GET
def booking_overview(request):
    """Show platform-wide booking metrics and charts to space reviewers only."""
    if not can_review(request.user):
        raise PermissionDenied

    # Build monthly booking counts for the current month and five preceding months.
    today = timezone.localdate()
    month_starts = []
    for offset in range(5, -1, -1):
        month_index = today.year * 12 + today.month - 1 - offset
        year, month_index = divmod(month_index, 12)
        month = month_index + 1
        month_starts.append(date(year, month, 1))

    # Use month labels that match the active interface language.
    month_names = {
        "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
        "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    }
    chart_language = "ar" if getattr(request, "LANGUAGE_CODE", "en") == "ar" else "en"
    month_labels = month_names[chart_language]
    monthly_values = []
    monthly_labels = []
    for index, month_start in enumerate(month_starts):
        if index + 1 < len(month_starts):
            next_month = month_starts[index + 1]
        elif month_start.month == 12:
            next_month = date(month_start.year + 1, 1, 1)
        else:
            next_month = date(month_start.year, month_start.month + 1, 1)
        monthly_values.append(
            Booking.objects.filter(date__gte=month_start, date__lt=next_month).count()
        )
        monthly_labels.append(f"{month_labels[month_start.month - 1]} {month_start.year}")

    # Position line-chart points within a fixed responsive SVG coordinate system.
    line_max = max(max(monthly_values, default=0), 1)
    line_points = []
    for index, (label, value) in enumerate(zip(monthly_labels, monthly_values)):
        x = 64 + index * 126
        y = 205 - round(value / line_max * 150)
        line_points.append({"x": x, "y": y, "label": label, "value": value})
    line_path = " ".join(
        ("M" if index == 0 else "L") + f" {point['x']} {point['y']}"
        for index, point in enumerate(line_points)
    )

    # Count each booking status for the column chart.
    status_items = []
    status_max = 1
    for index, (value, label) in enumerate(Booking.Status.choices):
        count = Booking.objects.filter(status=value).count()
        status_max = max(status_max, count)
        status_items.append({"label": label, "value": count, "index": index})
    for item in status_items:
        item["height"] = max(round(item["value"] / status_max * 145), 3)
        item["y"] = 205 - item["height"]
        item["x"] = 82 + item["index"] * 128

    # Calculate collected payments after subtracting confirmed refunds.
    payment_totals = Payment.objects.filter(
        status__in=[Payment.Status.PAID, Payment.Status.PARTIAL, Payment.Status.REFUNDED]
    ).aggregate(gross=Sum("amount"), refunded=Sum("refunded_amount"))
    gross_total = payment_totals["gross"] or 0
    refunded_total = payment_totals["refunded"] or 0
    return render(
        request,
        "bookings/admin_bookings.html",
        {
            "booking_count": Booking.objects.count(),
            "pending_count": Booking.objects.filter(status=Booking.Status.PENDING).count(),
            "approved_count": Booking.objects.filter(status=Booking.Status.APPROVED).count(),
            "paid_count": Booking.objects.filter(payment__status=Payment.Status.PAID).count(),
            # Provide platform-wide totals for the admin metric cards.
            "user_count": get_user_model().objects.count(),
            "space_count": Space.objects.count(),
            "published_space_count": Space.objects.filter(is_published=True, pending_approval=False).count(),
            "refund_pending_count": Payment.objects.filter(refund_requests__status="pending").distinct().count(),
            "net_revenue": gross_total - refunded_total,
            "monthly_points": line_points,
            "monthly_line_path": line_path,
            "status_chart": status_items,
        },
    )
