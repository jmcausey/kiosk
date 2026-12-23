# Kiosk — Living Information Canvas

Kiosk is a universal, passive ambient display: a continuously evolving arrangement of media and information designed to be watched rather than operated. Think of a calm, thoughtfully composed waiting-room monitor—not a conventional dashboard, slideshow, or operating-system screensaver.

The display is browser-based and independent of a particular operating system, window manager, or desktop environment. A computer, television, tablet, or other browser-capable screen can be a viewer.

## Design principles

- **Passive by default:** no keyboard, mouse, or touch interaction is required.
- **Living composition:** individual elements can appear, move, update, and recede independently.
- **Data and presentation are decoupled:** a source update should not refresh or interrupt the entire canvas.
- **Gentle motion:** slow transitions and restrained animation; respect reduced-motion preferences.
- **Resilient:** an unavailable source must not take down the rest of the display.
- **Composable:** media and data sources should be addable without rewriting the canvas engine.

## Architecture

    Browser / display client
            |
            v
    Canvas presentation engine
      - independent visual elements
      - layout and composition
      - transitions and motion
      - accessibility preferences
            |
            v
    Application API and source adapters
      - weather and environment
      - astronomy
      - images, video, and artwork
      - economic and public data
      - media and visualizations

The backend supplies content and data. The frontend decides how those pieces are composed and animated. The first milestone is intentionally small: establish a reliable browser canvas before connecting external data providers.

## Run locally

    python3 -m venv .venv
    . .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app:app --host 127.0.0.1 --port 8000 --reload

Open http://127.0.0.1:8000/ in a browser. The health endpoint is http://127.0.0.1:8000/api/v1/health. Private service connections are configured at http://127.0.0.1:8000/setup.

## Google connections

Kiosk supports optional, separately authorized, read-only Google Calendar and Gmail connections. Calendar displays the next event time without its title or location by default. Gmail displays only the unread count; message bodies and subjects are not fetched. Google credentials are encrypted in the local SQLite database.

1. In Google Cloud Console, create a project, enable the **Google Calendar API** and **Gmail API**, and configure the OAuth consent screen.
2. Create an OAuth client ID of type **Web application**. Add this authorized redirect URI: `http://127.0.0.1:8000/api/v1/integrations/google/callback`.
3. Copy `config/google-oauth-client.example.json` to `config/google-oauth-client.json` and fill in the client ID and secret. This real credentials file is ignored by Git.
4. Copy `.env.example` to `.env`. Generate secrets:

       python -c "import secrets; print(secrets.token_urlsafe(48))"
       python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

   Put the first value in `KIOSK_SESSION_SECRET` and the second in `KIOSK_TOKEN_ENCRYPTION_KEY`.
5. Restart Kiosk and visit `/setup` to connect Calendar and Gmail independently.

The application requests `calendar.events.readonly` and `gmail.metadata`; it does not request permission to send, modify, or delete mail or calendar events. Gmail metadata is a Google restricted scope. Public distribution requires OAuth verification, and Google's policy requires a security assessment when restricted-scope data is stored on or transmitted through your server. Do not expose the local Kiosk server to the public internet without HTTPS, secure cookies, and a reviewed deployment configuration.

Google News headlines are read from its public RSS feed and do not require account access. Additional feeds can be configured with `KIOSK_NEWS_FEEDS` in `.env`, as comma-separated `Display name|https://feed-url` entries.

Set `KIOSK_SHOW_EVENT_DETAILS=true` only if the display is in a private space. The default is false.

## Initial canvas

The current foundation includes:

- a responsive, full-viewport composition;
- a live local clock and date;
- a softly moving atmospheric background;
- an independently animated abstract signal;
- a weather panel that clearly indicates that no live provider is connected yet;
- reduced-motion support and a compact-screen layout.

No live weather, astronomy, or media provider is configured in this first milestone. Those will be added as independent source adapters, with graceful fallbacks when a source is unavailable.

## Roadmap

1. **Canvas foundation:** responsive display, independent elements, motion system, and health endpoint.
2. **Source adapters:** define a common interface, caching, refresh schedules, and failure states.
3. **First live scenes:** weather, astronomy, and curated imagery.
4. **Composition engine:** configurable element placement, timing, layering, and transitions.
5. **More media:** charts, headlines, video, audio-reactive visuals, and additional public data.
6. **Deployment:** simple browser-based launch and unattended display guidance for common platforms.

## Configuration

Initial canvas behavior is documented in config/canvas.yaml. Layout and visual styling currently live in the frontend; configuration-driven composition will be introduced after the first live sources are established.
