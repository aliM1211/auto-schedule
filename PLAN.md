AUTO-SCHEDULE – PLANNING PHASE

1. PROBLEM
It takes me a while to build a schedule, planning out the coming days, not
to mention an entire week. This program would save me a lot of time and
give me multiple viable timetables for the week to choose from.

For v1 it runs in the terminal. I enter my fixed commitments once (they're
saved for next time), then list the flexible activities I want to fit into
the week. The program places the flexible activities around my fixed ones
and shows me a complete timetable for the week. If I don't like it, I ask
for an alternative and it produces another one.

Done for v1 = I can plan my real week with it in a few minutes instead of
doing it by hand.

2. EVENT TYPES
- Fixed event: same day and time every week (e.g. lectures). Saved.
- One-off event: set day and time, this week only (e.g. this week's
  work shifts). Not saved. Can run overnight (e.g. 22:00–06:00).
- Flexible event: the system chooses the time (e.g. gym).


3. FUNCTIONAL REQUIREMENTS (MoSCoW)
Must:
- M1 The user can add fixed events (name, day, start time, end time)
- M2 The user can add flexible events (name, duration, times per week). A preferred time window is optional.
- M3 The system generates a timetable for the current week, placing all flexible events in free slots around the fixed events, and displays it
- M4 The user can ask for an alternative timetable, and the system produces a different valid one
- M5 Fixed events are saved to a file and reloaded the next time the program runs
- M6 The user can add one-off events for the current week (name, day, start time, end time), including overnight events

Should:
- S1 The system warns the user of a clash between fixed events before the timetable is generated (see Alt flow 1)
- S2 The system warns the user when there are too many events to fit into the week (see Alt flow 2)
- S3 The user can set a start and end time for their day (e.g. 7am–10pm); nothing is scheduled outside it
- S4 The user can delete a single event by name
- S5 The user can delete the entire schedule
- S6 The user can change a saved fixed or flexible event
- S7 A flexible event can have more than one preferred time window (e.g.
  early morning or late evening); the system may use any of them

Could:
- C1 Show the timetable live above the input area, updating as events are added
- C2 Colour-code the timetable by event type
- C3 'Hopefuls': flexible events that are only added if there's space left after everything else
- C4 Meal slots (e.g. lunch no later than 2pm)
- C5 Export the timetable as a .ics file to import into my phone's calendar
- C6 Preferred days for a flexible event

Won't (v1):
- App, website, calendar sync, scheduling beyond the current week

4. SCHEDULING RULES
- Every event must be at least 5 minutes long
- The system leaves at least 45 minutes of breathing space between a flexible
  event and any other event, so overruns don't push into the next one
- Fixed events can never be moved by the system
- Fixed events can never overlap
- If a flexible event has a preferred time window, the system must place
  it within that window. If not, the system can place it at any free time
  within the user's day.
- Flexible events are spread across the week rather than grouped together
  on the same days.
- The same flexible event is never scheduled more than once on the same
  day, unless the user allows it for that event.

5. NON-FUNCTIONAL REQUIREMENTS
- Security/privacy: all data stays on my machine; nothing is uploaded or
  made public
- Speed: a timetable (or alternative) is generated in under 10 seconds
- Availability: runs locally and works offline, with no server or internet
  needed, so it's ready to use any time
- Reliability: saved data isn't lost or corrupted if the program closes
  unexpectedly
- Usability: adding an event takes no more than a few prompts, with clear
  instructions and examples on screen
- Input validation: invalid input (e.g. 25:00, end before start, negative
  duration) gets a clear error message and doesn't crash the program
- Maintainability: code is split into clear parts (input, storage,
  scheduler, display) so features can be added in v2

6. DATA
- Fixed event: name, day, start time, end time
- Flexible event: name, duration, times per week, preferred time window
  (optional), allow more than once per day (Y/N, default N)
- Settings: day start time, day end time
- Stored in a local file (e.g. JSON)

Output: a weekly grid like Google Calendar. Days of the week are columns
across the top; time runs down the side from 00:00 to 23:59, with
anything outside my day start/end left empty.

7. MAIN FLOW
1. I run the program.
2. If saved fixed events exist, they're loaded and shown.
   First time: "Would you like to create a schedule? (Y/N)". N = exit.
3. The program asks whether I'm adding a fixed or flexible event, with a
   short definition and example of each. It recommends adding fixed
   events first.
4. Fixed: enter name, day, start time, end time.
   Flexible: enter name, duration, times per week, then:
     - "Any preferred time? (Y/N)". If Y, enter the window.
     - "Can this happen more than once in a day? (Y/N)"
5. Choose 'add' or 'discard'.
6. Repeat from step 3 until I choose 'generate timetable'.
7. The system generates and displays the timetable.
8. I either accept it (saved) or ask for an alternative (back to 7).

Alt flow 1 – Clash (fixed events)
At step 5, if the new fixed event overlaps an existing one, the system
warns me and shows both events. I must either change the new event's
time or discard it.

Alt flow 2 – Too many events
At step 7, if the flexible events can't all fit into the free time,
the system tells me which events couldn't be placed and by how much time
the week is over. I can then remove events, shorten them, reduce how
often they happen, or widen their preferred window, and try again.
This also covers impossible requests, e.g. an event set to 10x/week
that isn't allowed more than once a day.

8. RISKS / UNKNOWNS
- Display: a terminal grid from 00:00–23:59 is tall. With 30-min rows it
  is 48 rows × 7 columns. I may need to collapse empty hours or use
  scrolling. Libraries like `rich` can draw coloured tables.
- Scheduling quality: placing events is easy, but placing them WELL
  (spread across the week, no repeats on one day) is harder. Start
  simple and improve.
- Export to phone: a .ics file is the realistic route (Could C5).
