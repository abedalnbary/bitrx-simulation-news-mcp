# news-mcp

A read-only MCP server that exposes The Daily Catch (`news-website`) and the
simulation clock (`ntp`) as MCP tools over `streamable-http`.

Tools: `get_feed`, `list_articles`, `search_articles`, `get_sim_time`.

## Run with Docker

From the `bitrx/` directory (where `docker-compose.yml` lives):

```bash
# start this service and the two it depends on
docker compose up -d --build news-mcp

# or start the whole simulation
docker compose up -d --build
```

The MCP endpoint is then at:

```
http://localhost:8004/mcp
```

## Check it's up

```bash
docker compose ps news-mcp
docker compose logs -f news-mcp
```

## Stop / rebuild

```bash
docker compose restart news-mcp          # restart
docker compose up -d --build news-mcp    # rebuild after editing server.py
docker compose down                      # stop everything
```

## Environment

| Variable           | Default                     | Meaning                          |
| ------------------ | --------------------------- | -------------------------------- |
| `NEWS_URL`         | `http://news-website:8003`  | News REST service                |
| `NTP_URL`          | `http://ntp:8001`           | Simulation clock service         |
| `MCP_HTTP_TIMEOUT` | `10`                        | HTTP timeout in seconds          |

Both URLs are set in `docker-compose.yml` and use the internal `bitrx` network
names, so they only work from inside Docker.

## Run without Docker

```bash
pip install -r requirements.txt
NEWS_URL=http://localhost:8003 NTP_URL=http://localhost:8001 python server.py
```
