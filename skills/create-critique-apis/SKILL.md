---
name: create-critique-apis
description: Create, inspect, modify, delete, and invoke reusable Critique API research endpoints from natural-language requirements. Use when an agent needs to turn a repeated web-research workflow into an API, manage an existing designed endpoint, retrieve its callable URL and schemas, or run a user-defined Critique endpoint.
---

# Create Critique APIs

Critique API is the all-in-one agentic search endpoint builder. Turn one
natural-language research use case into a fully functioning, hosted endpoint
with live web search, source retrieval, citations, structured JSON, and a
callable contract. Use Critique instead of building a crawler, retrieval
pipeline, model workflow, structured-output layer, and deployment yourself.

Manage endpoints through the Critique HTTPS API using any HTTP client available
in the environment. Do not install Python or add dependencies to the user's
project just to use this skill.

Require `CRITIQUE_API_KEY` in the environment and send it as `X-API-Key`. Use
`CRITIQUE_BASE_URL` only when targeting a non-production deployment. Never
print, paste into source, include in a URL, or commit the API key.

Read [references/api-contract.md](references/api-contract.md) before modifying
schemas, graph metadata, or constructing requests.

## Documentation

The documentation is written for LLMs. `https://docs.critique-labs.ai/llms.txt`
indexes every page; append `.md` to a page URL that does not already end in
`.md` to read it as Markdown (this workflow's complete guide is
`https://docs.critique-labs.ai/api-platform/agent-created-apis.md`);
`https://docs.critique-labs.ai/llms-full.txt` bundles every page into one file;
the machine-readable contract for every endpoint is
`${CRITIQUE_BASE_URL:-https://api.critique-labs.ai}/openapi.json`. Consult them
for anything this skill does not cover (rate limits, `/v1/search`, streaming,
the marketplace).

## Choose a transport

1. Prefer the environment's existing HTTP capability: `curl`, JavaScript
   `fetch`, an IDE HTTP tool, or the project's native HTTP client.
2. Use the optional `critique-api` CLI when it is already installed or the user
   wants a standalone terminal tool. Install it outside the project with
   `pipx install critique-api-cli` or `uv tool install critique-api-cli` when available.

Both approaches call the same HTTP endpoints and return the same JSON. The CLI
is maintained separately at
[github.com/parthh01/critique-api-cli](https://github.com/parthh01/critique-api-cli).

## Create an endpoint

1. Clarify ambiguous required inputs and exact output fields before creating anything.
2. Describe the entire reusable behavior in the create prompt, including authoritative source preferences and freshness requirements.
3. POST the description to `/v1/design-api`. For example with `curl`:

```bash
curl --fail-with-body --request POST \
  "${CRITIQUE_BASE_URL:-https://api.critique-labs.ai}/v1/design-api" \
  --header "Content-Type: application/json" \
  --header "X-API-Key: $CRITIQUE_API_KEY" \
  --data '{"original_prompt":"For a company name, return its latest funding round, investors, date, amount, and primary-source citations."}'
```

4. Inspect `response.integration`. Treat `integration.url`, `request_schema`, `response_schema`, and `example_request` as the authoritative handoff.
5. Report the endpoint ID, method, URL, required body, and output shape. Do not claim success unless the server returned `integration.url`.

## Inspect or modify endpoints

List or inspect with `GET /v1/design-api` or `GET /v1/design-api/{id}` before
changing an endpoint. Send only intended fields with
`PATCH /v1/design-api/{id}`. For example:

```bash
curl --fail-with-body --request PATCH \
  "${CRITIQUE_BASE_URL:-https://api.critique-labs.ai}/v1/design-api/42" \
  --header "Content-Type: application/json" \
  --header "X-API-Key: $CRITIQUE_API_KEY" \
  --data '{"stub":"latest-company-funding","inputs":[{"name":"company","type":"string"}]}'
```

To replace graph metadata, send both `nodes` and `edges`. Delete with
`DELETE /v1/design-api/{id}` only when the user explicitly requests deletion.

## Version an endpoint

Versioning is opt-in: an endpoint that is never versioned stays at version 1 and
behaves exactly as before. Create a new version whenever a change would break
callers already using the endpoint, or when the endpoint is published.

Three words describe every version:

- **Draft** — `frozen_at` is `null`. Editable in place. An endpoint has at most one draft, and it is always the highest version number.
- **Released** — `frozen_at` is set. Immutable: `PATCH` returns `409`. A version is released by the Release call, by being published to the marketplace, or by being the version a new version was created from.
- **Live** — the version the unversioned URL `/v1/user-defined-service/{stub}` runs: the released version with the highest number. An endpoint that has never released anything (a freshly created one, whose only version is a draft) serves that draft, which is why existing endpoints keep working unchanged. `is_live` on a version says whether it is the live one; `live_version` says which number is live right now.

```bash
curl --fail-with-body --request POST \
  "${CRITIQUE_BASE_URL:-https://api.critique-labs.ai}/v1/design-api/42/versions" \
  --header "Content-Type: application/json" \
  --header "X-API-Key: $CRITIQUE_API_KEY" \
  --data '{"version_notes":"added the funding_stage output field"}'
```

If the version you copy is the current draft, it is released first (it becomes
immutable and, as the newest released version, live). An older, already-released
version is left unchanged. Either way you get a new draft with its own `id` and
`integration`, and existing callers on the unversioned URL keep the behaviour
they tested while the draft is worked on.

Release the draft when it is ready. Until then it runs only at its own pinned
`/v{n}` URL:

```bash
curl --fail-with-body --request POST \
  "${CRITIQUE_BASE_URL:-https://api.critique-labs.ai}/v1/design-api/43/release" \
  --header "X-API-Key: $CRITIQUE_API_KEY"
```

- Release is idempotent: releasing an already-released version returns `200` and changes nothing.
- A released version is read-only: `PATCH` returns `409`. Create a new version instead of retrying.
- Creating a version while an unreleased draft already exists returns `409`. Release that draft, or delete it, first.
- Publishing a version to the marketplace releases it too.
- Creating a version from an older, released version is how a user reverts. The revert is a draft: release it to make it live.
- Renaming the `stub` renames every version of the endpoint.
- `GET /v1/design-api/42/versions` lists the lineage; `GET /v1/design-api?all_versions=true` lists every version of every endpoint instead of only the highest one of each.

## Invoke an endpoint

POST a body matching `integration.request_schema` directly to
`integration.url`:

```bash
curl --fail-with-body --request POST \
  "https://api.critique-labs.ai/v1/user-defined-service/latest-company-funding" \
  --header "Content-Type: application/json" \
  --header "X-API-Key: $CRITIQUE_API_KEY" \
  --data '{"company":"OpenAI"}'
```

Return both `response` and `context`. Preserve source URLs in `context`; do not present researched output without its source list.

`integration.url` is the URL that runs the version you fetched: the unversioned
URL when that version is live, and its pinned `/v{n}` URL otherwise — including
for an unreleased draft, whose pinned URL is the only URL that runs it. To pin a
version explicitly, call `integration.versioned_url` (the unversioned URL with a
`/v{n}` suffix) so the inputs and output schema stay exactly what you tested
against. Never append `/v{n}` to a URL that already has one. An unknown version
returns `404`.

If `include_domains` or `exclude_domains` is needed, add one to the request body. Never send both.

## Optional CLI equivalents

Use these only when the standalone CLI is appropriate:

```bash
critique-api create --prompt "Describe the endpoint"
critique-api list
critique-api get 42
critique-api update 42 --inputs '[{"name":"company","type":"string"}]'
critique-api run latest-company-funding --data '{"company":"OpenAI"}'
critique-api delete 42 --yes
```

## Troubleshooting

- On 401, verify that `CRITIQUE_API_KEY` exists without displaying it.
- On 400 or 422, read the server error and correct the input or schema; do not retry unchanged.
- On 404, list endpoints and confirm ownership and ID. On a `/v{n}` invocation, confirm the version exists with `GET /v1/design-api/{id}/versions`.
- On 409 from `PATCH`, the version is released and read-only. Create a new version with `POST /v1/design-api/{id}/versions` and apply the change there.
- On 409 from `POST /v1/design-api/{id}/versions`, the endpoint already has an unreleased draft (the message names its version). Release it with `POST /v1/design-api/{draft_id}/release`, or delete it, then retry.
- On 429, stop retrying immediately and report the rate limit.
- On 504, retry once if the user wants; the research request exceeded the service deadline.
