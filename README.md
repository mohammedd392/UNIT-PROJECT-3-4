# EduSpace

**Find a space that fits the way you teach.**

[Wireframes & User Stories & UML Diagrams on Figma](https://www.figma.com/design/OHpcQIBXJvbt5gI6a78Sfy/UX-UI?node-id=30-2&t=3ayIKLcfy1Z4CdPd-1)

## What is EduSpace?

EduSpace is a bilingual web platform built with **Python and Django** for finding, booking, and managing educational spaces. It connects instructors, trainers, and event organizers with hosts who offer classrooms, computer labs, training halls, workshops, and creative studios.

A room with 20 seats might work for a lecture. A coding class for the same group needs 20 workstations, reliable internet, and a screen everyone can see. EduSpace helps organizers compare those details alongside availability and price before they book.

## Who uses EduSpace?

| Role | What they can do |
| --- | --- |
| **Organizers** | Find a suitable venue, reserve a time, pay online, and follow the booking through check-in. |
| **Hosts** | Showcase their spaces, set hourly rates, review requests, confirm arrivals, and manage refunds. |
| **Reviewers** | Check listings before publication, explain why a submission needs changes, and monitor activity across the platform. |

## 🔎 From search to check-in

### 1. Explore available spaces

Search by keyword or narrow the results by city, space type, group size, equipment, date, and time. Open a listing to browse the photo gallery, check the room layout, and see which amenities are included.

### 2. Plan the session

Choose a date, start time, end time, and activity. EduSpace calculates the total from the hourly rate and the length of the session. If the requested time overlaps a pending or approved booking for the same room, the form asks the organizer to choose another slot.

### 3. Pay and follow the request

Review the total and complete a test payment through Moyasar. The demo uses test cards and does not charge real money. Open **My Payments** to view the receipt and **My Bookings** to follow the host’s decision.

> **What does “Paid” mean?** Payment has been verified. The reservation is confirmed when the host approves it. If the host declines a paid request, EduSpace requests a refund of the remaining balance.

### 4. Arrive and keep track of time

Before an approved session, the booking page counts down to the start time. Once the host confirms arrival, the organizer can see how much time has passed since check-in and how much remains until the scheduled end.

## 🗓️ A workshop in practice

Imagine an instructor planning a Thursday afternoon coding workshop in Riyadh. The group needs a computer lab with 20 workstations and a projector. After comparing the available labs, the instructor chooses one that costs SAR 150 per hour.

| Example booking | Details |
| --- | --- |
| Session | Introductory coding workshop for 20 learners |
| Reserved time | Thursday, 2:00 PM – 5:00 PM, Riyadh time |
| Total cost | 3 hours × SAR 150 = **SAR 450** |
| Actual check-in | 2:15 PM |
| Timer at 3:00 PM | **45 minutes elapsed** · **2 hours remaining** |

The timer starts when the group arrives. The reservation still ends at 5:00 PM, keeping the room available for the next group on schedule.

## 🏫 Managing a space

Hosts can submit a listing with photos, location details, capacity, equipment, and an hourly rate. A reviewer checks each new submission before it appears in search results. If a listing needs changes, the host can read the reason, update the details, and submit it again.

Once the listing is live, the host dashboard brings together upcoming sessions, booking requests, and payment records. Hosts can review each request, confirm check-in during the reserved period, and respond to refund requests.

### When plans change

- **Before payment**, organizers can cancel eligible bookings from their account.
- **After payment**, organizers can request a full or partial refund from the receipt page, enter a reason, and track the decision.
- **After a partial refund**, the receipt shows the refund history. Further requests are limited to the remaining balance.

## 📊 Platform overview

The staff dashboard shows monthly booking trends, a breakdown by booking status, and net revenue after refunds. Reviewers can filter the booking list by status and see how many listings, users, and pending refund requests are on the platform.

## 🌐 Arabic and English

Users can switch between Arabic and English, with right-to-left navigation in Arabic. The layout adapts to phones and larger screens, and users can choose a light or dark theme. The language switcher changes the interface immediately. Listings use a saved translation when available and otherwise show the host’s original text. Automatic listing translation requires a separately configured service.

## 🛠️ How EduSpace is built

EduSpace uses **Django** to connect the pages people see with the rules behind each booking. Five Django applications share one database, each handling a separate part of the experience.

| Django app | Responsibility | Example from the workshop |
| --- | --- | --- |
| [accounts](EduSpace/accounts/) | Registration, sign-in, and the personal account overview | Shows recent bookings, payments, and reviews. |
| [spaces](EduSpace/spaces/) | Venue listings, search, owner dashboards, and listing moderation | Stores the lab and checks its public listing details. |
| [bookings](EduSpace/bookings/) | Booking requests, availability, host decisions, check-in, and booking dashboards | Reserves the lab from 2:00 PM to 5:00 PM and tracks the request. |
| [reviews](EduSpace/reviews/) | Ratings and written venue reviews | Stores the instructor’s rating and comment about the lab. |
| [payments](EduSpace/payments/) | Checkout, payment verification, receipts, and refunds | Matches the transaction to the instructor and the correct booking. |

### What happens behind the screen?

When the instructor selects **2:00 PM to 5:00 PM**, a Django **view** receives the request. The booking form checks the time and capacity, and Django **models** provide access to the room and its reservations in SQLite. A **template** then displays the booking summary and total. This is Django’s Model–View–Template (MVT) pattern in action.

At checkout, JavaScript opens the Moyasar payment form. When the instructor returns, Django uses the payment reference to retrieve the transaction directly from the **Moyasar API**. It checks the amount, currency, payment status, and booking details before marking the payment as paid. The project uses Moyasar’s test environment for demonstrations.

### Technologies at a glance

| Technology | How EduSpace uses it |
| --- | --- |
| **Python & Django** | Process requests, validate forms, and enforce permissions for organizers, hosts, and reviewers. |
| **SQLite & Django ORM** | Store and connect users, spaces, bookings, payments, and refund records. |
| **HTML, CSS & Bootstrap** | Build responsive pages with shared navigation and support for both text directions. |
| **JavaScript** | Update the booking timer, switch themes, and initialize the checkout form. |
| **Pillow** | Validate uploaded images for space listings. |
| **Django tests** | Check booking conflicts, permissions, payment verification, and refund behavior using simulated gateway responses. |

## 🔑 Demo login credentials

Use these local accounts to demonstrate the main roles:

- **Admin:** username `demo_admin` · password `EduSpaceAdmin26!`
- **Host:** username `demo_owner` · password `EduSpaceDemo26!`

## 🚆 Deploy on Railway

The repository includes Railway configuration for Railpack and a `railway.json` file for compatibility with projects that still use Railway Config as Code. The app applies database migrations, collects static files, and serves Django with Gunicorn when it starts.

Configure these variables in the Railway web service:

- `DJANGO_SECRET_KEY`: a long, private random value.
- `DJANGO_DEBUG`: `False`.
- `DATABASE_URL`: reference the PostgreSQL service's connection URL. Leave it unset for local SQLite development.

Railway supplies `RAILWAY_PUBLIC_DOMAIN` for the generated public domain; EduSpace uses it for allowed hosts and CSRF checks. The production database starts empty, so create or load the required accounts and venue records after migrations. Uploaded venue images currently use local media storage; add a persistent volume or object storage before relying on uploads in production.

