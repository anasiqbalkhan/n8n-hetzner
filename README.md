# n8n-hetzner server

Setup backup for the Hetzner server **178.105.236.143** (hostname `n8n`, Ubuntu 24.04, 2 CPU, 3.7 GB RAM + 2 GB swap).
It runs two production apps:

| App | URL | Runs as |
|---|---|---|
| n8n | https://n8n-hetzner.devsol.org | Docker container `n8n` (port 127.0.0.1:5678) |
| Watix CRM | https://crm.watix.org | Docker Compose project `watix` in `/opt/watix` (port 127.0.0.1:8080). Code: [crm-watix](https://github.com/anasiqbalkhan/crm-watix) |

Both sites are served over HTTPS by the system **Caddy** (`/etc/caddy/Caddyfile`, a copy is in [`caddy/Caddyfile`](caddy/Caddyfile)).

## What is in this repo

- `workflows/` — all n8n workflows, exported with `n8n export:workflow` (one JSON file per workflow).
- `caddy/Caddyfile` — the system Caddy config for both sites.
- `watix/docker-compose.yml` — the Watix stack (app, Postgres 17, Redis 7); passwords come from `/opt/watix/.env` (see `watix.env.example`).
- `scripts/export-workflows.sh` — re-export the workflows to update this repo.

## What is NOT in this repo (on purpose)

- **n8n saved credentials** (API keys, OAuth tokens, WhatsApp/Google/OpenAI logins). Workflows only reference them by name; after a restore they must be re-entered in n8n.
- **The n8n encryption key** and database (`n8n_data` volume: `/home/node/.n8n/config`, `database.sqlite`, about 2 GB including execution history).
- **Watix** `.env`, `config.toml` (R2 storage and app secrets) and its database.
- **One literal webhook key** in the *Ismag - Anas* workflow (node *Webhook -> Salez PK*, header `X-Webhook-Key`) is replaced with `REDACTED - re-enter in n8n`. The live workflow is unchanged.

Keep secrets out: never commit real `.env`, `config.toml` or credential files.

## Updating the workflow backup

```bash
/opt/n8n-hetzner/scripts/export-workflows.sh
cd /opt/n8n-hetzner && git add -A && git commit -m "Update workflows" && git push
```
The script redacts literal secret-looking header/query values; still check `git diff` before pushing.

## Rebuilding the server

1. Docker + compose plugin, Caddy (apt), a 2 GB swapfile (`vm.swappiness=10`).
2. n8n:
   ```bash
   docker volume create n8n_data
   docker run -d --name n8n --restart unless-stopped -p 127.0.0.1:5678:5678 \
     -e N8N_HOST=n8n-hetzner.devsol.org -e N8N_PROTOCOL=https -e N8N_PORT=5678 \
     -e WEBHOOK_URL=https://n8n-hetzner.devsol.org/ \
     -v n8n_data:/home/node/.n8n n8nio/n8n
   ```
   Restore the `n8n_data` volume from a data backup if you have one (keeps credentials, executions and the encryption key).
   Otherwise import the workflows: `docker cp workflows n8n:/tmp/wf && docker exec n8n n8n import:workflow --separate --input=/tmp/wf`, then re-create the credentials.
3. Watix: clone [crm-watix](https://github.com/anasiqbalkhan/crm-watix), build the image (`docker build -f docker/Dockerfile -t watix:latest .`), put `watix/docker-compose.yml` in `/opt/watix` with `.env` and `config.toml`, restore the database dump, `docker compose up -d`.
4. Copy `caddy/Caddyfile` to `/etc/caddy/Caddyfile`, `caddy validate`, `chown caddy:caddy /var/log/caddy/*.log`, `systemctl reload caddy`, and point the DNS A records to the server.
