# Critique designed API contract

Critique turns a natural-language research use case into a hosted agentic-search
endpoint. The platform handles live search, retrieval, citations, structured
output, and endpoint execution; the client only needs to follow the returned
contract.

Default base URL: `https://api.critique-labs.ai`

Send `X-API-Key: $CRITIQUE_API_KEY` on every `/v1/design-api` and `/v1/user-defined-service` request. Send JSON bodies with `Content-Type: application/json`.

## Lifecycle

| Operation | Method and path | Body |
|---|---|---|
| Create | `POST /v1/design-api` | `{"original_prompt":"..."}` |
| List | `GET /v1/design-api` | none |
| Inspect | `GET /v1/design-api/{id}` | none |
| Modify | `PATCH /v1/design-api/{id}` | changed fields only |
| Delete | `DELETE /v1/design-api/{id}` | none |
| Run | `POST /v1/user-defined-service/{stub}` | generated endpoint inputs |
| List versions | `GET /v1/design-api/{id}/versions` | none |
| Create version | `POST /v1/design-api/{id}/versions` | `{"version_notes":"..."}` (optional) |
| Release a version | `POST /v1/design-api/{id}/release` | none |
| Run a pinned version | `POST /v1/user-defined-service/{stub}/v{n}` | generated endpoint inputs |

Create, inspect, and modify return `{"response": <designed-api>}`. The designed API contains:

- `id`, `api_name`, `stub`, `original_prompt`, and runtime `template_prompt`
- `inputs`: required fields with types `string`, `number`, or `boolean`
- `output_format`: concise recursive response shape such as `{"answer":"string","score":"number"}`
- `nodes` and `edges`: editor metadata; graph execution is not currently the runtime
- `version`, `frozen_at`, `version_notes`, `is_latest`, `is_live`, `live_version`, and `versions` (see Versions)
- `integration`: callable URL, auth description, JSON Schemas, example body, code samples, and `agent_handoff`

`PATCH` accepts `original_prompt`, `template_prompt`, `inputs`, `output_format`, `api_name`, `stub`, `version_notes`, `nodes`, and `edges`. Stubs use lowercase letters, numbers, and hyphens. Input names use letters, numbers, and underscores and cannot start with a number. Arrays in `output_format` contain exactly one item schema. `version` and `frozen_at` are server-managed and are not accepted.

## Versions

Versioning is opt-in. An endpoint that is never versioned stays at version 1 and behaves exactly as before.

A version is a **draft** while `frozen_at` is `null` (editable; at most one per endpoint, always the highest version number) and **released** once `frozen_at` is set (immutable). The **live** version is the one the unversioned URL runs: the released version with the highest number, or — when the endpoint has never released any version, as with a single never-released v1 — its newest version, which is the draft. `is_latest` is the highest version number and no longer decides any URL.

- Every version is a separate resource with its own `id`. All versions of one endpoint share the `stub`, and `versions` lists the whole lineage ascending by version: `[{"id":12,"version":1,"frozen_at":"...","created_at":"...","updated_at":"...","is_latest":false,"is_live":true}, ...]`. The resource also carries `is_live` for itself and `live_version` for its lineage.
- `POST /v1/design-api/{id}/versions` copies a version's definition and graph into a new draft. If the source is the current draft it is released first (immutable and, as the newest released version, live); an older, already-released source is left unchanged, and the new draft becomes live only once it is released or published. It returns the new draft as a full designed API, including its `integration`. Creating a version from an older, released version is how an owner reverts. If the endpoint already has an unreleased draft, this responds `409` with `{"detail":"Version N is an unreleased draft. Release or delete it before creating another version."}`.
- `POST /v1/design-api/{id}/release` releases a draft: it becomes immutable and, being the newest released version, live. It is idempotent — releasing an already-released version responds `200` and changes nothing.
- A released version is read-only. `PATCH` against it returns `409` with `{"detail":"Version N is frozen. Create a new version to make changes."}`. Only `stub` and `version_notes` remain editable, and renaming the `stub` renames every version of the endpoint.
- Publishing a version to the marketplace releases it, because a public endpoint must be immutable.
- `GET /v1/design-api` returns the highest version of each endpoint (which may be a draft that is not live). Add `?all_versions=true` to list every version.
- `DELETE /v1/design-api/{id}` deletes that one version. If other versions remain, the endpoint keeps working and live is recomputed on the next request: deleting the last released version makes the remaining draft live again through the fallback.

`integration` carries both URLs:

- `integration.url` is the URL that runs this version: the unversioned URL when the version is live, and the pinned URL otherwise. An unreleased draft therefore advertises its pinned URL, the only URL that runs it. Code samples and `agent_handoff` always use `integration.url`.
- `integration.versioned_url` is always `<base>/v1/user-defined-service/{stub}/v{version}`.

Call the unversioned URL to run whatever is live; call `.../v{n}` to pin the inputs and output schema you tested against. A version that does not exist returns `404`.

When replacing graph metadata, include both arrays. Edge `source` and `target` values may reference node names for new graphs or returned node UUIDs for saved graphs.

## Runtime response

A successful invocation returns:

```json
{
  "response": {},
  "context": [
    {
      "id": 1,
      "metadata": {
        "title": "Source title",
        "url": "https://example.com/source",
        "content": "Relevant source content"
      }
    }
  ],
  "info": {"token_usage": 123}
}
```

The exact shape of `response` is the endpoint's `output_format`. Errors use an HTTP error status with either `error` or `detail` in the JSON body.
