# ADR-0015: ARD's and AI Catalog's Well-Known Names Are Equivalent Entry Sources

## Status
Proposed

## Context
§5.1's "Consumer resolution (normative)" paragraph, as it stood before this change, made one path mandatory for a
consumer and the other a courtesy:

> **Consumer resolution (normative).** A consumer resolving a domain's entries MUST fetch `/.well-known/ard.json`,
> and MUST honour a `rel="ard"` link. ARD's predecessor specified the path `/.well-known/ai-catalog.json` and the
> link relation `ai-catalog`; a consumer MAY additionally consult these, and a consumer that does treats them as
> equivalent entry sources. Consulting the predecessor names is a courtesy to resources published before this
> revision, not a conformance requirement: a consumer that resolves only `ard.json` and `rel="ard"` is fully
> conformant.

That paragraph entered in [PR 81](https://github.com/ards-project/ard-spec/pull/81), commit `a305a528`
(2026-08-26), "spec: publish v0.91 — promote the draft, single well-known path", whose patch also deleted ARD's own
`### 4.1 The Capability Manifest (ai-catalog.json)` and rewrote the Well-Known URI bullet from
`/.well-known/ai-catalog.json` to `/.well-known/ard.json`. So ARD itself published at the `ai-catalog.json` path
before v0.91, and the word "predecessor" is accurate when it is read as ARD's own earlier revision.

Read as the specification that came before ARD, which is the other reading the sentence admits, it is false.
`Agent-Card/ai-catalog` `specification/ai-catalog.md:3-5`, on `main` at
[`579333fa`](https://github.com/Agent-Card/ai-catalog/commit/579333fa30f843e7573deab9e2b2aa6b1b28f2a2):

> This is the official **AI Catalog v0.9 specification**, a **Release Candidate for v1.0**, published by the AI
> Catalog project for implementation and interoperability feedback.

Both of the names ARD called predecessor names are in that document's current text:
`/.well-known/ai-catalog.json` at `ai-catalog.md:1793` under Well-Known URI, `rel="ai-catalog"` at `:1814` under
Link Relation Discovery, and the well-known URI again in IANA Considerations as a registration that project intends
to make. The ARD consumer that reads §5.1 literally and skips the relation misses a catalog published in December
2026 under the live specification whose `urn:air` grammar ARD adopted in
[PR 119](https://github.com/ards-project/ard-spec/pull/119) (ADR-0011).

[Issue 117](https://github.com/ards-project/ard-spec/issues/117)'s G1 states the ask this way:

> **Ask:** ARD's well-known document is an AI Catalog document (`application/ai-catalog+json`, `specVersion`,
> `entries`, `host`), consumers MUST read `/.well-known/ai-catalog.json` and `rel="ai-catalog"`, and `ard.json`
> becomes the alias or goes away.

The consumer half of that ask does not survive contact with AI Catalog's own record.
`Agent-Card/ai-catalog` `adr/0011-no-well-known-requirement.md`, Status **Accepted**, Date **2026-04-02**, Decision:

> A `.well-known/ai-catalog` URI **should** be registered as a conventional discovery location for those who can and
> wish to use it. However, it is **not mandatory**—AI Catalogs may be served from any URL and discovered through
> multiple mechanisms including links, registry APIs, HTTP headers, documentation, or other out-of-band means.

Its Meeting Reference records who decided it and why: "2026-04-02 working group call. Darrel Miller noted that
enterprise registries are not going to be able to use `.well-known` as their primary discovery mechanism, so it
should not be the only option." The specification follows the ADR. `ai-catalog.md:1790` has hosts **MAY** serve a
catalog at the well-known URI, `:1795` has clients performing domain-level discovery **SHOULD** attempt it, and
`:1801` is "Use of the well-known URI is OPTIONAL."

So requiring an ARD consumer to read `/.well-known/ai-catalog.json` as the primary name requires it to fetch a path
no AI Catalog publisher is required to serve, and promoting that path over `ard.json` would not find a single
publisher that the equivalence below does not find.

AI Catalog's ordered procedure, `ai-catalog.md:1838-1845`, is the third element of the ask:

> 1. Fetch the target URL and inspect the HTTP response headers for a `Link` header with `rel="ai-catalog"`.
> 2. If no `Link` header is present and the response is an HTML document, parse the document for a `<link>` element
>    with `rel="ai-catalog"`.
> 3. If neither is found, optionally fall back to the well-known URI `/.well-known/ai-catalog.json` as described in
>    [Well-Known URI](#well-known-uri).

ARD's mechanism list named no HTTP `Link` header in any form, and its normative paragraph put the well-known fetch
first, which is the reverse of AI Catalog's last-resort position for it. The two orders have different starting
points: AI Catalog's procedure begins with an HTTP response an agent already holds for a page, and ARD's begins with
a domain name a registry is crawling.

This is gap G1 in issue 117.

## Decision
`/.well-known/ard.json` and `/.well-known/ai-catalog.json` are equivalent entry sources, and so are the link
relations `ard` and `ai-catalog`. §5.1 states the equivalence first and derives the consumer's obligations from it:

- A consumer MUST fetch `/.well-known/ard.json`, and MUST fetch `/.well-known/ai-catalog.json` when the first
  returns no document. A consumer that resolves entries at the first name it tries is not required to fetch the
  second.
- A consumer MUST honour `rel="ard"` and MUST honour `rel="ai-catalog"`, in an HTTP `Link` header
  ([RFC 8288](https://www.rfc-editor.org/rfc/rfc8288.html)) and in an HTML `<link>` element alike. §5.1's mechanism
  bullet covers both carriers, where it covered the HTML element only.
- A consumer resolving entries from an HTTP response it already holds MUST follow AI Catalog's order for the
  relation: the response's `Link` header, then a `<link>` element in the response when it is an HTML document, then
  the well-known paths. A consumer that starts from a domain name fetches the well-known paths first, as §5.1's
  paragraph has it.
- An AI Catalog document resolves as an ARD manifest: its `entries` are read under §4, and its other top-level
  members, `specVersion` among them, are transport-defined and ignored, which is what §5.1's Well-Known URI bullet
  already said of any other top-level member.
- A consumer MUST NOT read the absence of both well-known paths and both relations as the domain publishing no
  entries, because AI Catalog ADR-0011 leaves serving them optional and AI Catalogs "may be served from any URL".

The MUST on the ARD side is stricter than AI Catalog is about its own mechanisms, and that is deliberate. AI
Catalog's SHOULD binds an agent that is visiting a website for some other purpose; ARD's MUST binds a consumer that
has already decided to resolve a domain's entries, which is the narrower case. On a MAY, "equivalent entry source"
would not be a property a publisher could rely on: an AI Catalog publisher would be resolved by some conformant ARD
consumers and not others, which is the state G1 was filed about.

The Publishing paragraph changes with the consumer rule. It said "There is no need to serve the predecessor path or
relation as well" and "a publisher on the predecessor path SHOULD move to `ard.json`", which contradicts an
equivalence; it now says that either name reaches a conformant consumer, and that serving both reaches a consumer
written against v0.91, where consulting `ai-catalog.json` was optional.

The conformance tool follows. Publisher resolution mode fetches `ard.json`, falls back to `ai-catalog.json`, and
reports a publisher reachable only at `ai-catalog.json` **informationally** rather than as a warning that it "may not
be discovered", since §5.1 now requires a consumer to fetch that path. The informational message states the one
consumer population that does not fetch it: implementations written against v0.91.

## Alternatives Considered

**Issue 117's ask as written: `/.well-known/ai-catalog.json` is the primary name and `ard.json` becomes an alias or
goes away.** Rejected on AI Catalog ADR-0011, quoted above. A MUST on the `ai-catalog.json` path binds consumers to
fetch a path AI Catalog publishers are free not to serve, so it buys no publisher that the equivalence does not
reach, and it costs ARD its own registered-by-intent name. ARD's `ard.json` is also what every existing ARD
publisher serves, and this ADR has no count of them.

**SHOULD for the relation and the second path, matching AI Catalog's own strength exactly.** This is the form that
needs no argument: AI Catalog says clients **SHOULD** attempt the well-known URI (`ai-catalog.md:1795`) and agents
**SHOULD** check for the relation (`:1834`), so a SHOULD in ARD mirrors it and takes no position. Rejected because a
SHOULD leaves the equivalence unenforceable from the publisher's side, which is the half of G1 that reported a
concrete failure: a publisher following AI Catalog alone is found by some conformant ARD consumers and not others,
and neither the publisher nor a federated registry can tell which. ARD states a MUST on `ard.json` already, so a
weaker modal on the equivalent name would rank the two names it has just called equivalent.

**Leave `ard.json` mandatory and add the relation only.** Rejected: the failure G1 names is a publisher serving a
catalog at the AI Catalog path with no link relation anywhere, which is AI Catalog's Level 2 shape
(`ai-catalog.md:1882`, a Discoverable Catalog "MAY be served at the well-known URI `/.well-known/ai-catalog.json`").
The relation alone does not resolve that publisher.

**Adopt AI Catalog's order for every consumer, well-known last.** Rejected. A registry crawling a domain has no HTTP
response to inspect for a `Link` header until it fetches something, and ARD's Web Ingestion pipeline (§5.2) starts
from discovered URIs. Keeping the well-known paths first for a domain-level resolution and AI Catalog's order for a
response in hand gives each caller the order written for it, and the two agree on what they find.

**Say nothing about the HTTP `Link` header.** Rejected: step 1 of AI Catalog's procedure is the header, so a
consumer required to follow that order needs the header named as a carrier, and a publisher reading §5.1's mechanism
list needs to know ARD reads one.

## Consequences
- **Breaking for consumers, not for publishers.** A consumer that fetches only `/.well-known/ard.json` and honours
  only `rel="ard"` was "fully conformant" by the previous sentence and is not conformant now. Every publisher
  conformant before this change stays conformant, and publishers serving an AI Catalog become resolvable without
  changing anything.
- **ARD requires a mechanism its own bullet list did not name.** The HTTP `Link` header is new to §5.1. Publishers
  may emit it; consumers must read it.
- **ARD is stricter than AI Catalog about AI Catalog's mechanisms.** Three AI Catalog SHOULDs and MAYs become ARD
  MUSTs for an ARD consumer. AI Catalog's own conformance is untouched by this: an AI Catalog client that skips the
  well-known URI stays conformant to AI Catalog.
- **The conformance tool stops warning about a publisher at the AI Catalog path.** A run that produced one warning
  produces one informational message instead. `conformance/tests/test_publisher_resolution.py` pins the three
  outcomes of the fallback chain, with the two fetches stubbed in process.
- **§D.2's constraints list is unchanged**, because it lists checks on a manifest's contents and says nothing about
  resolution.
- **The rest of issue 117's G1 is not done here.** ARD's manifest is not declared an AI Catalog document: ARD still
  requires no `specVersion`, no `host` and no `application/ai-catalog+json` media type on the response, and §5.1
  does not follow nested catalog entries under a depth limit. An ARD manifest therefore still resolves as an AI
  Catalog document only when its publisher chose to make it one, which is a publisher-side requirement a later
  change can state.
