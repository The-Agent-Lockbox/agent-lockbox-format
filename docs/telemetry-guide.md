# Configuring telemetry for the Agent Lockbox Format

For teams that run AI agents and want test results (evals, red-teaming, behavioural tests) tied to the exact place in their OpenTelemetry traces where the agent acted. Normative text is in the specification, section 4.6 (link bases), section 6.2 (*OpenTelemetry-only deployments* and *Telemetry readiness*) and section 9 (check V12). This guide is the practical version. If you have no access to the agent's telemetry at all, see `docs/evidence-without-telemetry.md`.

ALF does not change your agents. How precisely it can locate behaviour depends on how your telemetry is configured. Most of what follows is configuration you may already have, or one setting away.

> Variable names and defaults below follow the OpenTelemetry specification and the GenAI semantic conventions as read in December 2026; the GenAI conventions are still marked "Development". Check your language SDK and instrumentation's documentation, since some instrumentations used other names in older versions.

## 1. Readiness levels

| Level | What ALF can locate | You need |
|---|---|---|
| **T0** | A time range only | Telemetry reaching the ALF sealer. Nothing else. |
| **T1** | The trace for each test | Trace context propagation end to end, and the stage set on your resource. |
| **T2** | The exact span (the model call, the tool call) | T1, plus GenAI instrumentation that records `gen_ai.response.id`, and a test target that exposes the provider's response id. |
| **T3** | The exact span, with the reply proved to match | T2, plus content capture, so the judged reply's digest can be compared with the span's output. |

Each verification report states, for every result, which level was reached and why (check V12). `alf otel-check` in the reference implementation reports the level each pipeline reaches from data you already send.

## 2. Checklist

### All levels: get a copy of your telemetry to the sealer

Add the ALF sealer as one more exporter in the OpenTelemetry Collector you already run. Your current backend is unaffected. Illustrative configuration:

```yaml
exporters:
  otlphttp/alf:
    endpoint: http://alf-sealer:4318
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlphttp/current-backend, otlphttp/alf]
```

Send logs too if your instrumentation records GenAI events as log records.

### T1: the trace

- **Accept W3C Trace Context.** `OTEL_PROPAGATORS=tracecontext,baggage` (the usual default). The test harness sends `traceparent` with each request and records the trace id in the result.
- **Do not strip `traceparent`.** API gateways, load balancers, proxies and message queues between the harness and the agent must pass the header through, or carry the context in message metadata.
- **Set the stage.** `OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=test` (or `development`, `staging`, `production`). If you cannot, configure the stage per sealer pipeline; it is then recorded as configured, not observed.
- **Keep test traffic.** Use `OTEL_TRACES_SAMPLER=parentbased_always_on` in test stages. With ratio sampling elsewhere, `parentbased_traceidratio` respects the caller's decision, so a harness that sends `traceparent` with the sampled flag set keeps every test trace while other traffic stays sampled. If you use tail sampling in the Collector, add a policy that keeps evaluation traces.

### T2: the span

- **Use GenAI instrumentation** for your model provider and agent framework, so inference calls produce `gen_ai.client.inference` spans and tool calls produce `execute_tool` spans.
- **Record `gen_ai.response.id`.** It is a recommended attribute on inference spans; confirm your instrumentation sets it.
- **Expose the response id to the harness** where possible, for example by returning it in a response header or field, or by testing through an OpenAI-compatible endpoint that returns it. If the harness never sees the id, ALF falls back to the trace (T1) or to content matching (T3).
- **Raise attribute limits** so GenAI attributes are not truncated or dropped: check `OTEL_ATTRIBUTE_VALUE_LENGTH_LIMIT`, `OTEL_SPAN_ATTRIBUTE_COUNT_LIMIT` and `OTEL_ATTRIBUTE_COUNT_LIMIT`.
- **Do not drop or rename `gen_ai.*` attributes** in Collector processors (attribute, transform or redaction processors). Redact values if you must; keep the attributes that identify spans.

### T3: the content

- **Turn on content capture** where policy allows: `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT=SPAN_ONLY` (or `EVENT_ONLY`, `SPAN_AND_EVENT`). The default is `NO_CONTENT`.
- **Or store content by reference.** The GenAI conventions support writing content to external storage and recording `_ref` attributes on spans. Give the ALF recorder read access to that store so it can match digests.
- **Decide by stage.** Content capture is a privacy decision. T3 is usually appropriate in development and test; T2 is usually the right level in production. ALF's ledger never holds the content itself, only digests (specification section 8).

### Everywhere

- **Synchronise clocks** (NTP or equivalent) on agents, harnesses and collectors. The time-window fallback depends on it.
- **Do not send telemetry rebuilt from transcripts as if it were first-hand.** Spans generated from an agent trajectory (for example by Harbor's `harbor-atif2otel`) are the harness's account again. Route them to a separate pipeline declared `converted`, or let the sealer's fingerprint check mark them (specification 6.2).

## 3. What each failure looks like

| Symptom in a verification report | Usual cause | Fix |
|---|---|---|
| Result located only to a time window | `traceparent` not sent, or stripped on the way | Send it from the harness; pass it through gateways |
| Trace `unresolved` | Trace sampled out, or exporter not sending to the sealer | `parentbased_always_on` in test; add the sealer exporter |
| Located to the trace, not the span | No `gen_ai.response.id` on spans, or harness never saw the id | Update instrumentation; expose the id to the harness |
| Span found, content not proved | Content capture off | Enable capture in test stages, or store content by reference |
| `derivation_mismatch` | Converted spans sent through a pipeline declared native | Route converted telemetry separately |
| Stage `unknown` | `deployment.environment.name` missing | Set it, or configure the stage per pipeline |

## 4. Minimal starting point

For a test environment, these settings reach T2 on most instrumented agents, with T3 if you add content capture:

```bash
OTEL_PROPAGATORS=tracecontext,baggage
OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=test
OTEL_TRACES_SAMPLER=parentbased_always_on
OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT=SPAN_ONLY
```

plus the Collector exporter above, and GenAI instrumentation that records `gen_ai.response.id`.
