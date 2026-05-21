# check-cable-worker

Cloudflare worker to check for outages at Vodafone.

> :warning: Unfortunately, the Vodafone API cannot be called from Cloudflare. So this project does not work in its current state.

## Usage

You can run the Worker defined by your new project by executing `wrangler dev` in this
directory. This will start up an HTTP server and will allow you to iterate on your
Worker without having to restart `wrangler`.

### Types and autocomplete

This project also includes a pyproject.toml with some requirements which
set up autocomplete and type hints for this Python Workers project.

To get these installed you'll need `uv`, which you can install by following
https://docs.astral.sh/uv/getting-started/installation/.

Once `uv` is installed, you can run the following:

```
uv venv
uv sync
```

Then point your editor's Python plugin at the `.venv` directory. You should then have working

### Scheduled (cron) testing

This Worker uses a `scheduled()` handler (Cron Trigger). To test it locally:

```sh
uv run pywrangler dev --test-scheduled
curl "http://localhost:8787/cdn-cgi/handler/scheduled?cron=*/5+*+*+*+*"
```

### Local secrets

Create a `.dev.vars` file (see `.dev.vars.example`) with:

- `VODAFONE_API_KEY`
- `VODAFONE_ADDRESS_JSON` (JSON string with keys `zip`, `city`, `street`, `streetNumber`)
- `NTFY_TOPIC_REFIX` (treat as secret when using public `ntfy.sh`)
autocomplete and type information in your editor.
