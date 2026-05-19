# Lucid Standard Import API Documentation

This document outlines the API interactions required to create a new, editable Lucidchart document from translated JSON data.

## 1. Authentication (OAuth 2.0 Authorization Code Flow)

Similar to Miro, Lucid requires OAuth 2.0 via a local redirect server.

### Application Setup
- **Redirect URI:** `http://localhost:<PORT>/auth/lucid/callback` (must be registered in the Lucid Developer Portal).
- **Required Scopes:** `lucidchart.document.content`

### Flow
1. **Authorize:** Redirect the user's browser to:
   ```
   https://lucid.app/oauth2/authorize?client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}&scope=lucidchart.document.content
   ```
2. **Callback:** The local server captures the `code` parameter.
3. **Token Exchange:** Make a POST request to get the token:
   - **Endpoint:** `POST https://api.lucid.co/oauth2/token`
   - **Payload (JSON):**
     ```
     grant_type=authorization_code
     code={AUTHORIZATION_CODE}
     client_id={CLIENT_ID}
     client_secret={CLIENT_SECRET}
     redirect_uri={REDIRECT_URI}
     ```

## 2. Standard Import Pipeline

Lucid does not allow creating a document object by object via REST. Instead, it uses a bulk import mechanism.

For local project-maintained notes on accepted Lucid Standard Import shape types, style fields, line endpoints, and translator maintenance rules, see [`docs/APIs/lucid-standard-import-reference.md`](lucid-standard-import-reference.md).

- **Endpoint:** `POST https://api.lucid.co/documents` (configurable)
- **Headers:** 
  - `Authorization: Bearer {ACCESS_TOKEN}`
  - `Lucid-Api-Version: 1`
- **Payload (multipart/form-data):**
  - `file`: A ZIP archive named `import.lucid` with Content-Type `x-application/vnd.lucid.standardImport`.
  - `title`: String name for the new board.
  - `product`: `"lucidchart"`

### The `.lucid` Archive Structure
The file uploaded must be a ZIP containing a `document.json` file at its root. If image bytes are embedded, they are stored below `images/` and referenced by filename only from the JSON. Lucid documents state the `images/` directory must stay under 50MB.

### `document.json` Schema

```json
{
  "version": 1,
  "product": "lucidchart",
  "pages": [
    {
      "id": "page1",
      "title": "Imported Board",
      "shapes": [
        {
          "id": "s1",
          "type": "rectangle",
          "boundingBox": { "x": 100, "y": 100, "w": 150, "h": 100 },
          "text": "Hello World",
          "style": {
            "fill": { "type": "color", "color": "#FFF9B1" }
          }
        },
        {
          "id": "img1",
          "type": "image",
          "boundingBox": { "x": 300, "y": 100, "w": 150, "h": 100 },
          "stroke": { "color": "#9CA3AF", "width": 1, "style": "solid" },
          "image": { "type": "image", "ref": "img1.png", "imageScale": "fit" }
        }
      ],
      "lines": [
        {
          "id": "l1",
          "lineType": "elbow",
          "endpoint1": {
            "type": "shapeEndpoint",
            "style": "none",
            "shapeId": "s1",
            "position": { "x": 1, "y": 0.5 }
          },
          "endpoint2": {
            "type": "shapeEndpoint",
            "style": "arrow",
            "shapeId": "img1",
            "position": { "x": 0, "y": 0.5 }
          },
          "stroke": { "color": "#333333", "width": 1, "style": "solid" },
          "text": [{ "text": "caption", "position": 0.5, "side": "middle" }]
        }
      ],
      "groups": [
        { "id": "group1", "items": ["s1", "img1"] }
      ],
      "layers": [
        { "id": "layer1", "title": "Imported Miro content", "items": ["s1", "img1", "l1", "group1"] }
      ]
    }
  ]
}
```

The current code uses these post-create endpoints only for lifecycle and verification:

- `GET /documents/{id}` for metadata reachability.
- `GET /documents/{id}/contents` for read-only shape/line count verification.
- `POST /documents/{id}/trash` to move a previous migration test upload to trash after a replacement upload succeeds.

## 3. Constraints & Frictions

- **File Size Limits:** The `document.json` safe limit defaults to **1.5 MB** and is configurable. The hard limit is **2 MB**. The total ZIP file must not exceed **50 MB**. Very large Miro boards may breach the safe JSON limit, requiring the script to intelligently split the import across multiple documents.
- **Write-Only / Creation-Only:** The Standard Import API is exclusively for *creating* documents. It cannot update an existing document. If an import fails halfway or needs appending, an entirely new document must be created.
- **Z-Order Management:** Lucid supports `zIndex` on shapes, lines, and groups. The script also preserves Miro order by sorting source items and serializing deterministically.
- **Renderer Verification Limit:** Local validation can prove schema and count parity, but the exact Lucid renderer output, first-open viewport, and private external image fetchability require a live import/view.
