# Kiosk — Display Specification

## Purpose

A living information canvas designed for passive viewing.
The kiosk is a watch-only display, not an interactive dashboard.

The display should be readable from a distance, move slowly,
and present information without requiring user interaction.

## Screen Layout

The screen is divided into three persistent regions:

### TIME — 15%
- Persistent clock and date.
- Current weather conditions.
- Scrolling weather updates and alerts.
- Weather data from weather_api at http://127.0.0.1:5000.

### MAIN — 70%
The primary information display.

Content sources:
- Gmail: messages and summaries.
- Google Calendar: upcoming events.
- News: headlines and summaries.
- Weather: daily conditions and forecasts.
- Astronomy: daily astronomical information.

Behavior:
- Display one primary item at a time.
- Use large, readable typography.
- Scroll vertically at a comfortable reading pace.
- Rotate automatically between content sources.
- Display relevant images at approximately 35% of
  the available MAIN content width.
- Use a transparent scrolling content area.

Main content container:
kiosk-main-message-space

### UP_NEXT — 15%
- Horizontal scrolling preview of upcoming content.
- Show what will appear next in MAIN.
- Keep movement slow and unobtrusive.

## Data Sources

- Gmail and Google Calendar through existing Google OAuth.
- Weather through the existing weather_api.
- News through a separate news integration.
- Astronomy through a separate data source.

Existing working integrations must be preserved.

## Design Principles

- Watch-only; no user interaction required.
- No desktop environment dependencies.
- Adapt to different screen sizes and resolutions.
- Avoid competing animations and simultaneous scrolling.
- Prioritize readability and calm, predictable movement.

## Implementation Order

1. Establish the three-region layout.
2. Implement MAIN content presentation and rotation.
3. Connect existing weather_api.
4. Connect Gmail and Calendar data.
5. Add news and astronomy.
6. Implement UP_NEXT.
7. Test on the primary and secondary computers.

## Acceptance Criteria

- All three regions remain visible.
- MAIN occupies the dominant portion of the display.
- Content rotates without user intervention.
- Text remains readable throughout scrolling.
- Failed data sources do not prevent the display from running.
- The kiosk launches successfully on different computers.
