# OAuth App Setup

This project needs one Miro OAuth app and one Lucid OAuth app. The local web service callback host must be `localhost`.

## Miro

Create or update a Miro OAuth app and configure the redirect URI to match the web service port:

```text
http://localhost:8765/auth/miro/callback
```

Required scope:

```text
boards:read
```

Save these values in `.env` or through `POST /api/config`:

```text
MIRO_CLIENT_ID=...
MIRO_CLIENT_SECRET=...
```

After OAuth completes, the web service saves:

```text
MIRO_ACCESS_TOKEN=...
```

## Lucid

Create or update a Lucid OAuth client and configure:

```text
http://localhost:8765/auth/lucid/callback
```

Required scope:

```text
lucidchart.document.content
```

Save:

```text
LUCID_CLIENT_ID=...
LUCID_CLIENT_SECRET=...
```

After OAuth completes, the web service saves:

```text
LUCID_ACCESS_TOKEN=...
```

## Redirect Mismatch Checklist

Provider redirect matching is exact. Check:

- Host is `localhost`.
- Port matches the running server.
- Scheme is `http`.
- Path is `/auth/miro/callback` or `/auth/lucid/callback`.
- There is no trailing slash.

If the server starts on a different port, update Miro and Lucid app settings or restart the server on the registered port.

