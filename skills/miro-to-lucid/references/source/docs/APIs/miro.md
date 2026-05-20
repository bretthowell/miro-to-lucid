# Miro REST API v2 Documentation

This document outlines the required API interactions for extracting board data from Miro, specifically tailored for a local, end-user middleware application.

## 1. Authentication (OAuth 2.0 Authorization Code Flow)

To access user boards, the script must authenticate using OAuth 2.0. Since this is a local application, it will use a local redirect server.

### Application Setup
- **Redirect URI:** `http://localhost:<PORT>/auth/miro/callback` (must be registered in the Miro App Settings).
- **Required Scopes:** `boards:read`

### Flow
1. **Authorize:** Redirect the user's browser to:
   ```
   https://miro.com/oauth/authorize?response_type=code&client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}
   ```
2. **Callback:** The local server captures the `code` parameter from the redirect.
3. **Token Exchange:** Make a POST request to exchange the code for a Bearer token:
   - **Endpoint:** `POST https://api.miro.com/v1/oauth/token`
   - **Payload (application/x-www-form-urlencoded):**
     ```
     client_id={CLIENT_ID}
     client_secret={CLIENT_SECRET}
     code={AUTHORIZATION_CODE}
     redirect_uri={REDIRECT_URI}
     grant_type=authorization_code
     ```

## 2. Board Extraction (Get Items API)

To get the structural data, we use the v2 Items endpoint.

- **Endpoint:** `GET https://api.miro.com/v2/boards/{board_id}/items`
- **Headers:** `Authorization: Bearer {ACCESS_TOKEN}`
- **Pagination:** The endpoint returns a `cursor`. If `links.next` is present or a `cursor` is provided, subsequent requests must include `?cursor={cursor}` to fetch all items. Limit is up to 50 per request. Absolute `links.next` URLs must remain on the configured HTTPS Miro API origin before the bearer token is attached.

Connectors are fetched separately through:

- **Endpoint:** `GET https://api.miro.com/v2/boards/{board_id}/connectors`
- **Pagination:** Same cursor/`links.next` handling as items, including same-origin HTTPS validation for absolute `links.next` URLs.
- **Connector model:** Miro v2 connectors have `start`/`end` item endpoints, optional endpoint `position` or `snapTo`, a `shape` such as `straight`, `elbowed`, or `curved`, optional captions, and style fields such as stroke color, width, style, and caps. The local fixture `tests/fixtures/miro-connector-board` exercises the subset currently translated.

### Data Schema (Item Object)

The response contains a `data` array of items. Each item has a base structure:

```json
{
  "id": "34587645...",
  "type": "sticky_note", // "shape", "text", "frame", etc.
  "geometry": {
    "width": 100,
    "height": 100,
    "rotation": 0
  },
  "position": {
    "x": 250,
    "y": -150,
    "origin": "center"
  },
  "data": {
    // Type-specific data
    "content": "<p>Hello World</p>",
    "shape": "rectangle" // For 'shape' types
  },
  "style": {
    // Type-specific styling
    "fillColor": "#FFF9B1"
  },
  "parent": {
    "id": "12345" // If inside a frame
  }
}
```

## 3. Constraints & Frictions

- **Rate Limiting:** Level 2 (approx. 20 requests/second). The script must implement retry/backoff logic.
- **Unsupported Items:** Complex widgets (e.g., Kanban boards, native mindmaps) may return as `type: "unsupported_item"` or missing structural components, representing a potential loss of fidelity.
- **Coordinate Origin Mapping:** Miro calculates coordinates from the `center` of an object by default, which must be mathematically translated to map to Lucid's top-left origin requirement.
- **Image Durability:** Image items can reference private Miro resource URLs. The extractor fetches image bytes with the current bearer token only when the resource host is trusted, writes cached bytes under `source-miro/images/`, and injects `data.imageRef` so replay and Lucid packaging do not depend on Miro serving that URL later. Trusted hosts default to the configured Miro API host and may be expanded with `MIRO_ALLOWED_RESOURCE_HOSTS`. Untrusted image URLs are preserved as URL-only assets and reported as uncached.
- **Replay Boundary:** Once a run archive exists, translation and packaging improvements should be tested from `source-miro` rather than by calling Miro repeatedly.
