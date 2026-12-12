# Agentic Resource Discovery Specification

**Federated Discovery and Search for Agentic Resources**

**Version**: v0.91
**Status**: Proposal
**Date**: August 26, 2026

**Authors**:

- Junjie Bu — Google
- R.V.Guha
- Shaun Smith — Hugging Face

## 1. Overview

LLMs increasingly rely on external capabilities — MCP tools, A2A agents, skills, and other callable services — to extend their functionality. In this document, we refer to these generically as agentic resources.

The **Agentic Resource Discovery Specification (ARD)** defines how agentic resources are described, discovered, and searched across federated networks.

This version (v0.91) restates the description layer in terms of JSON-LD and namespaces. An entry is a JSON-LD node whose terms come from a default namespace unless it declares otherwise. This is a repositioning, not a redefinition: existing manifests remain valid entries unchanged. What it adds is a `@context` seam, so an entry MAY draw terms from additional namespaces, and those terms become available to discovery without any change to this specification. Which namespaces beyond the default are recognized is left open and expected to grow over time; that evolution does not affect entries written today.

## 2. Motivation

The prevailing model requires users or developers to explicitly "install" or hardcode each agent before use. As the ecosystem scales to thousands or millions of agents, we need a model where LLMs can discover and invoke agents dynamically, similar to how search engines discover web pages.

Agent descriptions tend to be generic, and most LLMs currently select tools by including all descriptions in the context window — which does not scale. ARD addresses this by moving discovery outside the LLM into a dedicated search service, where richer signals (representative queries, publisher identity, compliance metadata, usage patterns) can be leveraged without consuming context window tokens.

Grounding the description layer in JSON-LD extends the same reasoning. A resource is described once, on its own domain; a discovery service indexes the terms it recognizes and preserves the rest; and a publisher can enrich an entry with domain-specific vocabulary without waiting for a revision of this specification.

## 3. Core Design Principles

ARD is guided by the following core design principles to ensure scalability, interoperability, and ease of adoption:

### 3.1 Search-First Discovery

Rather than requiring users or systems to pre-install agents (analogous to the mobile app store paradigm), ARD promotes a model where agents are discovered dynamically through search. Registries maintain a shared, continuously updated index, making capabilities discoverable the moment they are published.

### 3.2 Scalability Beyond Context Windows

Traditional tool selection relies on injecting all descriptions into the LLM's context window, which does not scale. ARD moves the selection problem outside the LLM into a dedicated search service, leveraging information retrieval techniques to scale to thousands or millions of capabilities without consuming context window tokens.

### 3.3 Artifact-Agnostic Envelope

The specification does not define or constrain the internal schema of specific agent types (MCP, A2A, etc.). Instead, it acts as a clean envelope that uses a `type` term (formatted as an RFC 6838 / IANA Media Type) to identify what an artifact is, delegating the definition of artifact-specific metadata to the respective protocol specifications.

The `type` term is an open media-type string: any syntactically valid media type is accepted. For common agentic resources and discovery services, the standard recognized types are:

* `application/mcp-server-card+json` — MCP Server Card
* `application/a2a-agent-card+json` — A2A Agent Card
* `application/agent-card+json` — generic Agent Card
* `application/agent-skills+json` — Agent Skill metadata descriptor (JSON)
* `application/agent-skills+md` — Agent Skill defined in Markdown (or `text/markdown; profile="urn:air:agent-skills"`)
* `application/agent-skills+zip` / `application/agent-skills+gzip` — packaged Agent Skill archive
* `application/agent-plugins+zip` / `application/agent-plugins+gzip` — packaged Agent Plugin archive
* `application/ai-registry+json` (or `application/ai-registry`) — ARD Registry search service (§5.3)
* `application/ai-catalog+json` — nested manifest / catalog of entries

> **[!NOTE] IANA Registration Status**: The types above (such as `application/a2a-agent-card+json`, `application/mcp-server-card+json`, and the `agent-skills` / `agent-plugins` types) are de-facto community standards tracking towards formal registration. Implementers should note that while well-known path directories (like `/.well-known/agent-card.json`) are officially registered permanent entries, full type registrations are pending working group joint submission and the format may change. In the meantime, omit strict verification of these types by intermediaries.

### 3.4 JSON-LD Entries and Namespaces

An entry is a JSON-LD node. Terms written plainly, without a prefix, belong to the default namespace — the same terms a manifest uses today, interpreted the same way. Through the entry's `@context`, a publisher MAY additionally draw terms from other namespaces to describe the resource. A consumer processes the terms it recognizes and preserves the others (§5.3.1). This keeps a single entry model while making the vocabulary open at the edges rather than closed.

### 3.5 Universal Baseline for Federation

To guarantee that any system can participate in discovery regardless of its execution stack, an Agent Registry **MUST** expose a standard HTTP REST search interface. While specialized protocols may be used for execution, discovery requires a universal baseline that any HTTP client can access.

### 3.6 Separation of Concerns

To maintain a clean and implementable standard, the protocol delegates operational details:

* **Authentication is Delegated**: Agent authentication is handled by the specific artifact protocol, not the discovery layer.
* **Distribution is Infrastructure**: Mechanisms for physical delivery (OCI, npm, etc.) are left to backend implementation and are not part of the discovery record.

## 4. The ARD Entry

The unit ARD describes, indexes, and returns is the **ARD entry** — the description of a single agentic resource in a form that can be found by search. ARD is defined over ARD entries; the container an entry travels in (a hosted manifest, a web page, an API response) is a transport concern, addressed in §5.

**This specification defines the ARD entry.** An ARD entry is not the same object as a catalog entry, and the two should not be conflated. A catalog entry is a publisher's listing of a resource: its obligation is to accommodate whatever the publisher wishes to describe, so it commits to as little as possible. An ARD entry is a description carrying the signals a search service requires in order to make resources comparable across publishers who have never coordinated: its obligation is to guarantee that those signals are present and uniformly addressable.

The two are related but distinct. ARD adopts the core terms of the default namespace (§4.2) and layers on the terms discovery depends on — chiefly `representativeQueries`, which an ARD entry is expected to carry. It follows that **every ARD entry is a well-formed catalog entry, but not every catalog entry is an ARD entry** — a listing that omits the discovery terms remains a perfectly valid catalog entry and is simply not discoverable through ARD. ARD keeps this expectation soft at the schema level: a missing or under-populated `representativeQueries` is flagged by conformance tooling as a warning, not a hard validation failure, so entries emitted by existing tooling still validate (§4.2).

Because the definitions are separate, each specification's conformance is self-contained: a change to what a catalog entry requires does not change what an ARD entry requires, and vice versa.

Within this specification, "entry" means "ARD entry" unless stated otherwise.

### 4.1 An ARD Entry Is a JSON-LD Node

An entry is a JSON-LD node describing an agentic resource. Its terms acquire meaning through the **ARD base context**, published at `https://agenticresourcediscovery.org/context/v1`, which maps the core terms to IRIs under the default namespace (`https://agenticresourcediscovery.org/ns#`).

A conforming consumer MUST expand an entry with the ARD base context as the initial expansion context (the JSON-LD `expandContext` option). An entry's own `@context`, when present, is applied after the base context: it MAY add or override namespaces but does not remove the base. Under this rule the core terms resolve to their IRIs and namespaced terms (e.g. `okf:taxonomy`) resolve through the prefixes the entry declares.

Carrying `@context` in the entry itself is OPTIONAL. An entry that omits it — including every entry published against the predecessor format — is interpreted by any consumer that applies the base context, and needs no changes. An entry SHOULD include `"@context": "https://agenticresourcediscovery.org/context/v1"` (optionally as the first element of an array whose later elements add local namespaces) when it may be read by generic JSON-LD tooling that has not been told to apply the base context — most importantly when embedded as in-page markup. The consequence is deliberate: an entry with no `@context` is interpretable only by a consumer that knows it is an ARD entry and applies the base context. That is the trade for terse authoring and backward compatibility.

### 4.2 Entry Terms

The default namespace supplies definitions for the terms below; ARD determines which of them an entry is required to carry. An ARD entry MUST carry:

| Term | Requirement | Notes |
| :--- | :--- | :--- |
| identifier | MUST | Globally unique discovery handle. Domain-anchored URN in AI Catalog's grammar, `urn:air:<publisher>:<name>[:<kind>]`, where `<name>` has publisher-defined structure and `<kind>` is optional; see Appendix C. The JSON-LD `@id` MAY mirror it. |
| type | MUST | Artifact type as an IANA Media Type (§3.3). |
| url _or_ data | MUST (exactly one) | Value-or-reference (§4.3). |

`displayName` is SHOULD, not MUST, so that one document can satisfy this specification and AI Catalog at once. AI Catalog makes `displayName` an OPTIONAL member of a [Catalog Entry](https://github.com/Agent-Card/ai-catalog/blob/main/specification/ai-catalog.md#catalog-entry), and a publisher serving a single document as both an AI Catalog catalog and an ARD manifest was rejected by `ard-entry.schema.json` (§D.1) for omitting a member the other specification lets it omit.

| Term | Requirement | Notes |
| :--- | :--- | :--- |
| displayName | SHOULD | Human-readable name for the entry. Set it whenever the entry is the only place a human-readable name for the resource can be found, which is the case for an artifact that embeds no canonical name of its own, as a dataset, a model blob or a skill bundle doesn't. A present `displayName` is authoritative for display and a consumer SHOULD render it as given, even where it differs from a name the referenced artifact carries. The conformance tester flags an absent `displayName` as informational on a type whose artifact embeds a name of its own and as a warning on any other type (§D.2). |

A consumer resolves an entry's display name in this order: (1) the entry's `displayName`, when present; (2) the referenced artifact's own canonical name, when it is available in the entry's inline `data` or in an artifact the consumer has already fetched or cached; (3) the `<name>` component of the entry's `identifier` URN, verbatim (Appendix C). A consumer SHOULD avoid fetching an artifact automatically for the sole purpose of naming it while rendering a list of entries, and a registry SHOULD resolve the name once at ingestion, alongside the other metadata it derives, and cache the result; a fetch a user or application explicitly asks for is not a fetch on the rendering path. This order is ARD's requirement on an ARD consumer, and it is the order AI Catalog gives for presenting a catalog listing in [Resolving an Artifact's Display Name](https://github.com/Agent-Card/ai-catalog/blob/main/specification/ai-catalog.md#resolving-an-artifacts-display-name), so a consumer rendering a listing implements one order for both.

An ARD entry SHOULD additionally carry `representativeQueries`, and `capabilities` is recommended where it applies; these are the discovery signals, so they are described in full here rather than by reference.

| Term | Requirement | Description |
| :--- | :--- | :--- |
| representativeQueries | SHOULD | Sample natural-language queries a user might issue that this resource can serve — the signal a registry builds its semantic index from. An entry without it cannot be found by search, which is what distinguishes an ARD entry from a bare catalog entry. SHOULD contain 2–5 examples. It is not hard-required: the schema does not reject an entry that omits it or supplies a different count — the conformance tester flags those as warnings (§D.2), so output from existing tooling still validates. |
| capabilities | MAY | Short skill or tool tokens (e.g. `["WeatherTool"]`) enabling fast structured filtering without fetching the full artifact. |

The remaining terms are optional and descriptive.

| Term | Description |
| :--- | :--- |
| description, tags, version, updatedAt, metadata | Descriptive terms. |
| publisher | An AI Catalog Publisher object identifying the entity responsible for the artifact. ARD requires its `identifier` and leaves `displayName` optional on its own side. The `publisher` filter key (§5.3.1) is derived from the URN and does not match this term; the path key `$.publisher.identifier` does. |
| trustManifests | An array of trust manifests, each attributed to one contributor; discussed in §4.5. ARD does not constrain a manifest's internal schema beyond `contributor`, but registries are expected to inspect and verify each one. |

Terms from any additional namespace declared in the entry's `@context` MAY also appear and become available as filter dimensions (§5.3.1) with no change to this specification.

### 4.3 Value or Reference

An entry's artifact content is delivered by exactly one of two mutually exclusive terms — `url` (a reference to the artifact document) or `data` (the document inline). An entry MUST NOT carry both.

### 4.4 Examples

A plain entry — no `@context`, so its terms resolve to the default namespace:

```json
{
  "identifier": "urn:air:acme.com:server/weather",
  "displayName": "Weather Data Node",
  "type": "application/mcp-server-card+json",
  "url": "https://api.acme.com/mcp/weather.json",
  "capabilities": ["WeatherTool", "ForecastTool"],
  "description": "Enterprise weather MCP server for live telemetry.",
  "representativeQueries": [
    "what is the current wind speed in Chicago",
    "get the 5-day forecast for Seattle"
  ]
}
```

The same entry enriched with terms from an additional namespace via `@context`. Unprefixed terms remain in the default namespace; the prefixed terms (here, a publisher's own extension namespace) become filter dimensions:

```json
{
  "@context": {
    "acme": "https://acme.com/vocab#"
  },
  "identifier": "urn:air:acme.com:server/weather",
  "displayName": "Weather Data Node",
  "type": "application/mcp-server-card+json",
  "url": "https://api.acme.com/mcp/weather.json",
  "capabilities": ["WeatherTool", "ForecastTool"],
  "description": "Enterprise weather MCP server for live telemetry.",
  "representativeQueries": [
    "what is the current wind speed in Chicago",
    "get the 5-day forecast for Seattle"
  ],
  "acme:serviceTier": "enterprise",
  "acme:region": ["us-east", "eu-west"]
}
```

A skill entry from a solo developer, no trust ceremony required:

```json
{
  "identifier": "urn:air:github.com:alice-dev/pptx-creator",
  "displayName": "pptx-creator",
  "type": "application/agent-skills+md",
  "url": "https://github.com/alice-dev/pptx-creator",
  "description": "Create professional PowerPoint presentations following brand guidelines.",
  "representativeQueries": [
    "turn these bullet points into a branded slide deck",
    "make a PowerPoint from this outline"
  ]
}
```

### 4.5 Identity and Trust

Identity binding, compliance attestations, provenance, and cryptographic signatures are carried in the optional `trustManifests` term, an array of AI Catalog Trust Manifest objects. Each element groups one contributor's claims about the artifact and MAY carry its own signature. Array order carries no trust or precedence, and a consumer MUST evaluate each element independently; an entry MAY carry more than one manifest from the same contributor. An absent `trustManifests` and an empty array are equivalent. This keeps the entry lightweight for simple use cases while providing a robust hook for enterprise compliance, separate from the artifact's native operational metadata. ARD requires only `contributor` on each manifest, for the binding rule in §4.5.1, and does not constrain an element's internal schema, so a trust manifest defined by any framework, SPIFFE, a DID method or an enterprise PKI, is structurally valid. This is agnosticism about the framework, not indifference to trust: a federated registry is expected to inspect each manifest and verify it according to the framework that manifest declares (§4.5.2). Each manifest's attestations, provenance, and signature are inputs to verification and to trust-aware filtering and ranking — not a black box to be passed through unread.

#### 4.5.1 Contributor Authority Binding

A manifest's `contributor` MUST be an absolute URI [RFC3986] identifying the party to whom that manifest's claims are attributed. A signed manifest's `signature.signer` MUST exactly equal its `contributor`, compared as decoded JSON strings, case-sensitively and without URI normalization, as AI Catalog's Contributor Identity requires.

An element of `trustManifests` whose `contributor` denotes the `<publisher>` domain embedded in the entry's discovery identifier (Appendix C) is the entry's publisher manifest. A verifying registry MUST NOT treat a manifest whose `contributor` does not denote that `<publisher>` domain as the entry's publisher manifest. The trust domain aligns with the publisher only when the two are the same domain: both are compared as lowercase ASCII A-labels, so an internationalised domain name is converted before the comparison. A subdomain does not align. This is ARD's defense against namespace squatting: an entry claiming `urn:air:google.com:...` is rejected by a verifying registry unless it carries a publisher manifest that produces a verifiable attestation issued by `google.com`.

Subdomains such as `dev.acme.com`, staging hosts, and vendor-hosted or multi-tenant hosts often run at a lower trust level than `acme.com`, and must not be able to publish under its namespace. A subdomain that is its own trust domain publishes under its own name, as in `urn:air:prod.acme.com:weather`, or is delegated by the publisher at the key, DID, or trust bundle layer. Exact matching also means a verifier needs no Public Suffix List. For example, with the identifier `urn:air:acme.com:weather`, the contributors `spiffe://acme.com/ns/prod/sa/weather` and `did:web:acme.com` align and denote the publisher, while `spiffe://prod.acme.com/ns/prod/sa/weather` and `spiffe://acme.com.evil.example/...` do not. A manifest whose `contributor` does not align is not the entry's publisher manifest, so the paragraph below governs it: the entry is not rejected for carrying it, and its claims stand on their own.

A verifying registry MUST NOT reject an entry because some other element's `contributor` denotes a party other than the publisher. A third-party manifest attributes its claims to that party and makes no claim on the publisher's namespace; a registry that cannot authenticate it MUST treat its claims as unverified rather than treat the entry as squatted.

The discovery identifier and the security principal are otherwise decoupled — the former is a stable searchable handle, the latter a dynamic cryptographic credential.

#### 4.5.2 Verification

ARD does not define a signing or verification procedure of its own. The signed payload, its canonicalization, signature processing, and key resolution are defined by the trust framework each manifest declares in its own `trustSchema` (through its `governanceUri` and `verificationMethods`). ARD mandates only the contributor-authority binding of §4.5.1; two implementations verifying the same manifest defer to the same declared framework. A future ARD profile MAY pin a concrete default scheme, but this specification does not. A federated registry SHOULD run the verification each declared framework specifies and MAY use the outcome in filtering, ranking, and admission decisions; a registry that passes an unverified trust manifest through untouched forfeits the trust the federation depends on.

Entries in `trustManifests[].attestations` can carry verifiable claims across distinct scopes — including **organizational compliance** (e.g., `SOC2-Type2`, `HIPAA-Audit`), **artifact security scans** (e.g., SARIF analysis of the artifact's content), **build provenance and SBOMs** (e.g., SLSA, in-toto DSSE), **transparency-log receipts** (e.g., SCITT/ANS registrations), and **runtime evaluations**. Consumers and registries should interpret each attestation according to its scope: an organizational compliance attestation applies to the publisher's control environment rather than the safety of a specific artifact, whereas artifact-scoped attestations (such as security scans or build provenance) should identify the evaluated artifact by cryptographic digest inside the referenced attestation document so the claim cannot be reattached to a modified artifact. Note that the `digest` field on the attestation item covers the referenced attestation document itself.

A relevance score returned by Search (§5.3.2) reflects semantic relevance only and MUST NOT be interpreted as a trust, compliance, or safety judgment; trust evaluation is fully decoupled.

## 5. Discovery

Discovery is what ARD is fundamentally about, and it spans this entire section: how entries are published and ingested (§5.1–5.2), how a client searches the resulting index (the search API, §5.3), and how registries compose across a federation (§5.4). It operates in two layers:

1. **Static Discovery**: A decentralized publishing mechanism where developers and enterprises publish entries as static documents or in-page markup.
2. **Dynamic Discovery**: Active, searchable services (Registries) that index published entries and expose the dynamic search API.

### 5.1 Discovery Mechanisms

Publishers advertise entries via the following mechanisms. Each points a consumer at a source of entries; the entries themselves follow §4 regardless of how they are found.

* **Well-Known URI**: Hosting a manifest of entries at `https://{domain}/.well-known/ard.json`, or at AI Catalog's path `https://{domain}/.well-known/ai-catalog.json`, which the Consumer resolution paragraph below makes an equivalent entry source. The manifest is a JSON document with an `entries` array of ARD entries (§4); any other top-level members are transport-defined and ignored by ARD. Its shape is given by the `ardManifest` definition in the entry schema (Appendix D).
* **In-page markup**: Embedding entry JSON-LD in a web page describing the resource, discoverable by ordinary web crawling.
* **Agentmap Directive**: Adding an entry-source directive in `robots.txt` (e.g. `Agentmap: https://example.com/entries.json`).
* **Link Relation**: Including `<link rel="ard" href="...">` in the `<head>` of a document, or returning a `Link` header in an HTTP response, as in `Link: <https://example.com/entries.json>; rel="ard"` ([RFC 8288](https://www.rfc-editor.org/rfc/rfc8288.html)). The relation `ai-catalog` carries the same meaning in both places, which the Consumer resolution paragraph below states.
* **DNS**: Publishing a Service Binding (SVCB) record at `_index._agents.{domain}` that points a consumer at the domain's entry source, which may be a static manifest of entries or an Agent Registry search endpoint. The record is defined by [draft-mozleywilliams-dawn-dnsaid](https://datatracker.ietf.org/doc/draft-mozleywilliams-dawn-dnsaid/) §3.2, which names this specification as an example of what the index points at, and `_agents` and `_index` are the two labels that document asks IANA to register in the RFC 8552 registry (its §7.2). A publisher using this mechanism takes the record's `TargetName` and service parameters from that document; ARD constrains only what sits behind the index, which is an entry source whose entries follow §4.

**Earlier DNS example names (informative).** Revisions of this specification through v0.91 gave `_entries._agents.example.com` and `_search._agents.example.com` as the DNS examples. Neither label was requested of IANA, by this specification or by any other, and this specification no longer names either one. A consumer resolving a domain's entries through DNS queries `_index._agents.{domain}` only.

**Consumer resolution (normative).** `/.well-known/ard.json` and `/.well-known/ai-catalog.json` are equivalent entry sources, and so are the link relations `ard` and `ai-catalog`. An AI Catalog document resolves as an ARD manifest: its `entries` are read under §4, and its other top-level members, `specVersion` among them, are transport-defined and ignored by ARD. A consumer resolving a domain's entries MUST fetch `/.well-known/ard.json`, and MUST fetch `/.well-known/ai-catalog.json` when that path returns no document; a consumer that resolves entries at the first name it tries is not required to fetch the second. A consumer MUST honour a `rel="ard"` link and MUST honour a `rel="ai-catalog"` link, in an HTTP `Link` header ([RFC 8288](https://www.rfc-editor.org/rfc/rfc8288.html)) and in an HTML `<link>` element alike. A consumer that resolves entries from an HTTP response it already holds MUST follow the order AI Catalog gives for the relation in [Link Relation Discovery](https://github.com/Agent-Card/ai-catalog/blob/main/specification/ai-catalog.md#link-relation-discovery): the response's `Link` header, then a `<link>` element in the response when it is an HTML document, then the well-known paths. AI Catalog leaves serving either name OPTIONAL for a publisher (AI Catalog [ADR-0011](https://github.com/Agent-Card/ai-catalog/blob/main/adr/0011-no-well-known-requirement.md), Accepted 2026-04-02: a well-known URI is "**not mandatory**"), and AI Catalogs "may be served from any URL", so a consumer MUST NOT read the absence of both well-known paths and both relations as the domain publishing no entries; the other mechanisms above remain.

**Publishing (informative).** Publishers publish entries at `/.well-known/ard.json` and emit `rel="ard"`. Either name reaches a conformant ARD consumer, so a publisher already serving `/.well-known/ai-catalog.json` or emitting `rel="ai-catalog"` for AI Catalog needs no second document and no second relation to be an ARD entry source. Serving both names costs a copy, a symlink, or a 301, and it reaches a consumer written against ARD v0.91, where consulting `/.well-known/ai-catalog.json` was optional.

### 5.2 Ingestion Pipelines

Agent Registry instances populate their indexes through ingestion pipelines:

* **Web Ingestion (Required)**: Crawling entry sources — hosted manifests and in-page markup — from discovered URIs. All ARD implementations MUST support this.
* **Additional Pipelines (Optional)**: Registries may support scanning git repositories, npm registries, or OCI registries as indicated by their configuration.

### 5.3 The Search API

The search API is the dynamic half of discovery. An Agent Registry **MUST** expose a standard HTTP REST search interface to guarantee universal federation. The operational base URL for these endpoints is discovered dynamically by identifying entries whose `type` is `application/ai-registry+json`. The `url` of such a well-known entry is the registry's **base URL**, and a client appends the endpoint path (for example `/search`). The `url` of a `RegistryReferral` in a search response's `referrals[]` is instead the referred registry's **search endpoint**, already complete, and a client MUST NOT append `/search` to it.

#### 5.3.1 The Query Model

The `POST /search` and `POST /explore` endpoints accept a common `query` object with three members: `@context`, `text`, and `filter`. Each endpoint defines its own additional parameters alongside `query` (see §5.3.2 and §5.3.3) and its own presence requirements for `text` and `filter`.

```json
{
  "query": {
    "@context": { "okf": "https://openknowledgeformat.org/ns#" },
    "text": "find me a flight booking agent",
    "filter": {
      "type": ["application/a2a-agent-card+json"],
      "tags": ["finance"],
      "okf:taxonomy": ["us-gaap"],
      "$.trustManifests[*].attestations[*].type": ["SOC2-Type2"]
    }
  }
}
```

| Field | Type | Description |
| :--- | :--- | :--- |
| @context | Object/String | Optional. Binds the prefixes used in `filter` keys, exactly as an entry's `@context` binds the terms it carries. Layered on the ARD base context (§4.1); absent, only the base context applies. |
| text | String | Natural-language description of the need. Narrows the result set by semantic relevance. |
| filter | Object | Structured constraints. A key is a term name, the derived key `publisher`, or a JSONPath query; values are arrays (a bare scalar is accepted as a single-element array). |

`text` and `filter` compose: an entry is in the matched set if it satisfies the relevance criteria for `text` (when present) AND every constraint in `filter` (when present).

**Term resolution.** A filter key that names a term is resolved to its IRI through the query's effective context — the ARD base context plus the query's `@context` — and matched against entries by that IRI, not by the literal key string. This is what makes namespaced filtering work across publishers: a client filtering on `okf:taxonomy` matches any entry whose author bound the same namespace, regardless of the prefix that author chose (`okf:`, `openknowledge:`, …), because both sides resolve to the same IRI. Core terms (`type`, `tags`, `capabilities`, `version`, …) resolve through the base context and need no `@context`.

**Filter keys.** A filter key takes one of three forms, told apart by its first character. A key beginning with the root identifier `$` is a **path key**: a JSONPath query, [RFC 9535](https://www.rfc-editor.org/rfc/rfc9535), evaluated against the entry. A key that is one of the reserved names a registry derives rather than reads, of which this specification defines one, `publisher`, is a **derived key**. Any other key is a **term key**, resolved to its IRI as above.

**Path keys.** A path key MUST be a well-formed and valid JSONPath query as RFC 9535 defines, and MUST carry at least one segment; the bare root identifier is not a filter key. A registry evaluates it with the entry as the query argument and obtains a nodelist, and the constraint matches the entry when any node of that nodelist equals any of the constraint's values, compared as JSON values per RFC 9535 Section 2.3.5.2.2. A node whose value is an array or an object equals no string constraint value. So `$.trustManifests[*].attestations[*].type` matches an entry carrying any manifest carrying any attestation of that type, and the wildcard selectors say where the walk happens instead of leaving it to the shape of the value.

**A path key's first segment names a term.** The name selector of a path key's first segment is resolved to its IRI through the query's effective context, exactly as a term key is, and a registry reads the member the entry carries for that IRI. Later segments are literal JSON on the raw member, because ARD does not expand `trustManifests`, `metadata`, or inline `data` into the JSON-LD graph (§4.1). Not expanding a member is a statement about the graph, not about inspection: registries verify `trustManifests` per §4.5.2. A term whose name is not a `member-name-shorthand` under RFC 9535 Section 2.5.1.1, which is every prefixed term and every term carrying `-` or `.`, can only be written as a bracketed name selector, so `$['okf:taxonomy'][*]` rather than `$.okf:taxonomy`. A path key whose first segment carries anything other than a single name selector names no term, and a registry MAY reject it with a 400 error.

**The ARD Filter Path Profile.** A registry that has to answer an arbitrary JSONPath query is a different proposition from one that has to answer a fixed set of shapes, so ARD requires a named subset of the query language rather than all of it. A path key is in the **ARD Filter Path Profile** when it is built from the root identifier and child segments only, each segment carries exactly one selector, and every selector is a name selector or a wildcard selector. A conforming registry MUST support every path key in the profile, on every term it indexes. A registry MAY reject a path key outside the profile with a 400 error: descendant segments, filter selectors, index selectors, array slice selectors, a segment carrying more than one selector, and the function extensions of RFC 9535 Section 2.4 are all outside it. A registry that does accept one of those MUST evaluate it as RFC 9535 defines and MUST NOT give it a local meaning.

The profile falls where it does because a key built from name and wildcard selectors describes a static path through an entry, which a registry can index before any query arrives, and the existential match above falls out of that index. A filter selector is a predicate over entry content that has to be evaluated per entry, it carries RFC 9535's comparison type system and its `match()` and `search()` function extensions with it, and it is the attack surface RFC 9535 Section 4.1 names, along with the descendant segment. An index selector and an array slice selector are outside the profile because no array an ARD entry carries is ordered: the order of `trustManifests` carries no trust or precedence (§4.5), and `tags`, `capabilities`, and `representativeQueries` are sets, so `$.trustManifests[0].contributor` constrains a position that means nothing.

**Two keys under one array.** Each filter key is evaluated as its own query over its own nodelist, so a registry MUST NOT require that two path keys selecting through the same array be satisfied by the same element: `{"$.trustManifests[*].contributor": ["did:web:acme.com"], "$.trustManifests[*].attestations[*].type": ["SOC2-Type2"]}` matches an entry where one contributor supplies the attribution and another supplies the attestation. A client that requires both claims from one contributor evaluates the manifests itself (§4.5), or sends the filter selector `$.trustManifests[?@.contributor=='did:web:acme.com'].attestations[*].type`, which a registry MAY reject under the profile above.

**The deprecated dot-path form.** A key that is not a path key and carries a `.` is a dot-path, the form this subsection defined before path keys: a literal dotted member path whose walk through an array is implicit. It is deprecated, and a client SHOULD send the path key instead. A registry SHOULD accept a dot-path key, and MUST evaluate it as the path key obtained by prefixing the root identifier, turning each dotted name into a child segment carrying that name selector, and inserting a wildcard child segment after every segment that selects an array, so `trustManifests.attestations.type` is evaluated as `$.trustManifests[*].attestations[*].type`, and `metadata.location` as `$.metadata.location`. That insertion depends on the entry's values, which is the reason for the deprecation: a path key states where the walk happens, and a dot-path leaves it to the data. A single-name key carries no `.` and is a term key rather than a dot-path, so `type`, `tags`, and `okf:taxonomy` are unaffected.

**Filter Semantics**: When the value at a resolved term key or derived key is an array, a constraint matches if any element satisfies it; a path key is governed by the nodelist rule above. Within a single key, values are combined with OR; across keys, with AND.

**Extensibility**: Any term an entry carries MAY be used as a filter key with no specification change: core terms, path keys into non-expanded members, and any namespaced term the query binds in `@context`. A registry that indexes a term makes it filterable.

The `publisher` filter key is a derived key: a registry computes it from the `<publisher>` segment of an entry's URN identifier (Appendix C) rather than reading it from the entry, so it is not a path key and has no path form. It does not match the entry's `publisher` term (§4.2): an entry MAY carry a Publisher object whose `identifier` denotes a party other than the URN publisher domain, and a filter on `publisher` matches the URN segment only. A client constraining the Publisher object sends the path key `$.publisher.identifier`.

**Registry Support**: Registries SHOULD support filtering on common standard terms; support for `$.metadata.*` and other extension terms is registry-defined. A registry MAY reject a filter that references an unsupported term path with a 400 error.

#### 5.3.2 Search (POST /search)

Accepts a `query` (§5.3.1) and returns entries ranked by relevance. For Search, `text` is required; `filter` is optional.

**Request Schema:**

```json
{
  "query": {
    "text": "find me a flight booking agent",
    "filter": {
      "type": ["application/a2a-agent-card+json"]
    }
  },
  "federation": "referrals",
  "pageSize": 5
}
```

In addition to the `query` object (§5.3.1), Search accepts:

| Field | Type | Description |
| :--- | :--- | :--- |
| federation | String | Optional. auto (default), referrals, or none. |
| pageSize | Integer | Optional (root-level). Max results to return per page (default: 10, max: 100). |
| pageToken | String | Optional (root-level). Pagination token to retrieve the next page. |

**Response Schema:**

The response returns entries with additional relevance scores, plus optional referrals. The `score` parameter denotes semantic relevance ranking (0–100) computed by the search registry, indicating how well the entry satisfies the natural language query. It is strictly an informational relevance metric and MUST NOT be interpreted by orchestrators as a cryptographic trust, compliance, or safety rating. Trust evaluation is fully decoupled and handled independently via the trust manifest (§4.5).

Each result is an AI Catalog [Catalog Entry](https://github.com/Agent-Card/ai-catalog/blob/19208af2f8adbc0a6457e3ff36ce691a304fbd97/specification/ai-catalog.md#catalog-entry) with ARD's `score` and `source` beside its own members, so a result MUST carry what a Catalog Entry requires, `identifier`, `type` and exactly one of `url` or `data`, and MAY carry any other Catalog Entry member and any ARD term (§4.2). Beyond those, a registry returns what is useful for selecting among results and MAY omit the rest — `representativeQueries` in particular serve indexing rather than presentation and are normally omitted. A result is therefore not necessarily a complete ARD entry (§4.2); its `identifier` names the authoritative one. Note that `url`, where present, addresses the artifact (an Agent Card, Server Card, and so on) — not the ARD entry that describes it. A normative operation for retrieving a complete entry by `identifier` is out of scope for this draft; a client that needs the full entry obtains it from the source that published it.

```json
{
  "results": [
    {
      "identifier": "urn:air:acme.com:agent/assistant",
      "displayName": "Corporate Assistant (A2A)",
      "type": "application/a2a-agent-card+json",
      "url": "https://api.acme.com/agents/assistant.json",
      "score": 95,
      "source": "https://registry.acme.com/api/v1/"
    },
    {
      "identifier": "urn:air:example.com:weather-server",
      "displayName": "Global Weather Service",
      "type": "application/mcp-server-card+json",
      "url": "https://weather.example.com/mcp",
      "capabilities": ["WeatherTool"],
      "score": 88,
      "source": "https://finder.external.org/api/"
    }
  ],
  "referrals": [
    {
      "identifier": "urn:air:nlweb.ai:registry/public",
      "displayName": "Public Agent Finder",
      "type": "application/ai-registry+json",
      "url": "https://finder.nlweb.ai/search"
    }
  ],
  "pageToken": "eyJwYWdlIjogMn0="
}
```

##### 5.3.2.1 Query Processing and Resolution (Informative)

While this specification mandates the REST interface for interoperability, implementations may employ advanced techniques to resolve natural language queries to specific agent endpoints. An example flow, drawing from research on Agent Naming Services (ANS) and Federated Registries, involves the following steps:

1. **Semantic Translation & Embedding**:
   * **LLM Query Interpretation**: The Registry uses an LLM to extract specific multi-dimensional requirements from the natural language `text` field, translating it into structured capability attributes (e.g. domain: travel, skill: flight_booking, constraints: meal_preference).
   * **Vector Embeddings**: The Registry may also convert the query description into a dense vector embedding to understand semantic meaning (e.g. matching "foreign exchange" to "forex" or "international money transfer").
2. **Global Discovery via Federated Routing**:
   * Advanced implementations may execute this query against a federated network. For example, using semantic attributes or embedding vectors to perform a search across a Distributed Hash Table (DHT) (e.g. an extended IPFS Kademlia DHT) or by leveraging DNS for AI Discovery ([draft-mozleywilliams-dawn-dnsaid](https://datatracker.ietf.org/doc/draft-mozleywilliams-dawn-dnsaid/)) to discover authoritative registries for specific domains, whose organizational index record is the DNS mechanism in §5.1.
   * This maps the semantic capabilities to cryptographic digests or endpoints of agents that possess those skills across the federated network.

#### 5.3.3 Explore (POST /explore) — Optional

Accepts a `query` (§5.3.1) and returns an aggregation over the matched set rather than ranked entries. Explore lets clients introspect a registry — for example, "which artifact types are available?" — and obtain facet breakdowns narrowed by the same `text` and `filter` as Search. For Explore, `text` and `filter` are both optional; when both are absent, the aggregation covers the entire registry.

**Request Schema:**

```json
{
  "query": {
    "text": "currency conversion",
    "filter": {
      "$.trustManifests[*].attestations[*].type": ["SOC2-Type2"]
    }
  },
  "resultType": {
    "facets": [
      { "field": "type" },
      { "field": "publisher", "limit": 50 }
    ]
  }
}
```

In addition to the `query` object (§5.3.1), Explore accepts:

| Field | Type | Description |
| :--- | :--- | :--- |
| resultType | Object | Required. The shape of result to compute. The only defined shape is facets (below); future shapes such as counts or sample extend this field without protocol changes. |

Each element of `resultType.facets`:

| Field | Type | Description |
| :--- | :--- | :--- |
| field | String | Required. Term path to aggregate (same syntax as filter keys, §5.3.1). |
| limit | Integer | Optional. Maximum number of buckets returned. Default: 20. |
| minCount | Integer | Optional. Suppress buckets with counts below this threshold. |

**Response Schema:**

```json
{
  "resultType": "facets",
  "facets": {
    "type": {
      "buckets": [
        { "value": "application/mcp-server-card+json", "count": 1247 },
        { "value": "application/a2a-agent-card+json", "count": 389 }
      ],
      "otherCount": 23
    },
    "publisher": {
      "buckets": [
        { "value": "acme.com", "count": 412 }
      ]
    }
  }
}
```

Each bucket carries `value` and SHOULD carry `count` (the number of matching entries; a registry MAY omit it where counts cannot be computed efficiently). `otherCount` reports the number of matching entries in buckets beyond `limit`.

Facets are computed over the full matched set, not a single page. For semantic text queries, the registry applies a relevance cutoff: entries whose relevance falls below the cutoff are excluded from the matched set. The cutoff is registry-defined, but within a single registry the same cutoff governs both Search results and Explore facets. The cutoff and the relevance score (§5.3.2) reflect relevance only and MUST NOT be interpreted as a trust, compliance, or safety judgment.

Explore does not federate; it is scoped to the registry queried. Federated discovery is the role of Search (§5.3.2), via its federation modes (§5.4). A registry that does not implement Explore returns a `501 Not Implemented` HTTP status code.

#### 5.3.4 List (GET /agents) — Optional

Deterministic browsing, designed for developer portals. Highly cacheable, relies on strict database filtering, and does not support relevance-based sorting.

Each item in `items` is an AI Catalog Catalog Entry, so it MUST carry `identifier`, `type` and exactly one of `url` or `data`, and MAY carry any other Catalog Entry member and any ARD term (§4.2), as a Search result does (§5.3.2).

**Parameters:**

| Parameter | Type | Description |
| :--- | :--- | :--- |
| filter | String | EBNF filter expression. |
| orderBy | String | Sorting fields (e.g. name, created_at DESC). |
| pageSize | Integer | Max results (default: 20, max: 100). |
| pageToken | String | Pagination token. |

#### 5.3.5 Protocol Wrappers (Optional)

While the REST API is mandated as the floor for interoperability, a Registry **MAY** additionally expose its search capability natively via an MCP Tool or an A2A Skill to preserve native orchestrator flows.

The return response from these protocol-specific wrappers **MUST** follow the same entry model as defined in this specification. However, the request format for these wrappers may differ slightly to accommodate protocol-specific conventions and is pending further definition.

### 5.4 Federation

Because the REST API is mandated, Registry-to-Registry routing (federation) becomes a simple HTTP operation. The client controls federation through the federation query parameter:

* **auto**: The Registry queries upstream registries automatically, merges their results with its own, and returns a unified response. The client gets a single merged result set.
* **referrals**: The Registry returns its results plus entries for other Registries the client may query. The client decides which to follow.
* **none**: The Registry searches only its own index.

This gives the client full control over the federation topology without requiring complex protocol translation layers.

#### Example: Referrals Mode

**Request:**

```json
{
  "query": {
    "text": "find me a flight booking agent"
  },
  "federation": "referrals"
}
```

**Response:**

```json
{
  "results": [
    {
      "identifier": "urn:air:acme.com:agent/expense",
      "displayName": "Corporate Expenses",
      "type": "application/a2a-agent-card+json",
      "url": "https://internal.corp/agents/expense.json",
      "score": 97,
      "source": "https://finder.internal.corp"
    }
  ],
  "referrals": [
    {
      "identifier": "urn:air:nlweb.ai:registry/public",
      "displayName": "Public Agent Finder",
      "type": "application/ai-registry+json",
      "url": "https://finder.nlweb.ai/search"
    },
    {
      "identifier": "urn:air:example.com:registry/travel",
      "displayName": "Travel Agent Finder",
      "type": "application/ai-registry+json",
      "url": "https://travel.finder.example/search"
    }
  ]
}
```

### 5.5 Observability (Informative)

Implementations can correlate discovery, federation, consumer-side trust verification, resource selection, policy decisions, and native-protocol handoff using distributed tracing. This subsection is non-normative: tracing is optional and introduces no ARD conformance requirements or changes to entry schemas or Registry API bodies.

For Registry HTTP operations (`POST /search`, `POST /explore`, and `GET /agents`), implementations are encouraged to use [W3C Trace Context](https://www.w3.org/TR/trace-context/) headers (`traceparent` and, where appropriate, `tracestate`). Client and Registry spans can correlate a discovery request with the Registry work it triggers. In automatic federation, a Registry can propagate context on outbound upstream requests; in referrals mode, a client can correlate the referral it follows with the subsequent Registry request.

Federated registries are trust boundaries. Implementations should validate inbound trace context, apply local acceptance and sampling policies, and avoid blindly trusting caller-supplied trace identifiers or sampling flags. Before forwarding context to an external registry or resource, they should filter or omit internal `tracestate` and caller metadata, including baggage. Telemetry collection and export should also minimize sensitive data: queries, credentials, trust-evidence contents, and resource URLs or identifiers may expose private information. The W3C Trace Context specification's security and privacy guidance applies at each boundary.

On the consumer side, telemetry can correlate the discovery result and its contributing Registry with trust-evidence verification, selection or rejection, and any policy or authorization decision before native-protocol invocation. These stages should remain distinguishable: discovery is not authorization, provider acceptance is not a verified outcome, and a rejected candidate should have decision telemetry without a downstream invocation. Trace correlation records that a decision occurred; it does not establish that the decision was valid or that the resource is trustworthy.

For native-protocol handoff, implementations can continue context when discovery and invocation happen inline and the selected protocol supports propagation. When discovery results are cached and invoked later, or work crosses an independent execution boundary, an [OpenTelemetry span link](https://opentelemetry.io/docs/concepts/signals/traces/#span-links) can correlate the invocation with the earlier discovery context. Propagation follows the native protocol's supported mechanisms and local trust policy; where context cannot be propagated, local correlation can identify the handoff boundary without modifying the discovered artifact.

Trace context is operational metadata, not ARD entry data, a `trustManifests` claim, an authorization grant, or an input to relevance `score`. For concrete span names and attributes, implementations should consult applicable [OpenTelemetry semantic conventions](https://opentelemetry.io/docs/specs/semconv/) and AAIF semantic-convention work as it becomes available, rather than treating this subsection as a new ARD telemetry schema.

## 6. Integration Example

A user asks an orchestrator: "Book me a flight to Tokyo and file the travel expense report."

1. The orchestrator queries the enterprise Agent Registry with federation: "referrals".
2. The Registry returns an internal expense agent, plus referrals to other Registries.
3. The orchestrator follows a referral to a public Agent Registry and queries it for flight booking agents.
4. The orchestrator now has both capabilities and can proceed to invoke them using their respective protocols (e.g. A2A for booking, MCP for expense filing).

---

## Appendix A: Filter Expression Syntax

The filter parameter in the List API (GET /agents) uses a simple EBNF-like format for structured constraints.

| Filter Field | Type | Description |
| :--- | :--- | :--- |
| displayName | String | Case-insensitive name filter. |
| type | String | Comma-separated media types (OR logic). |
| publisherId | String | Comma-separated publisher IDs (OR logic). |
| createdAfter | String | ISO 8601 timestamp. |
| updatedAfter | String | ISO 8601 timestamp. |

Logical AND is used across different parameters; OR is used within a single parameter with multiple values (comma-separated).

## Appendix B: Standard Error Codes

| HTTP Code | Error Code | Description |
| :--- | :--- | :--- |
| 400 | INVALID_ARGUMENT | Malformed query or invalid filter syntax. |
| 401 | UNAUTHENTICATED | Invalid or missing credentials. |
| 404 | NOT_FOUND | Non-existent agent or registry. |
| 429 | RATE_LIMIT_EXCEEDED | Too many requests. |
| 500 | INTERNAL_ERROR | Internal server failure. |

## Appendix C: Agent Naming URN Format {#appendix-c:-agent-naming-urn-format}

The discovery identifier is an AI Catalog `urn:air` identifier ([AI Catalog, Catalog Entry](https://github.com/Agent-Card/ai-catalog/blob/main/specification/ai-catalog.md#catalog-entry); ADR-0011):

```text
urn:air:<publisher>:<name>[:<kind>]
```

- `<publisher>` is the fully qualified domain name of the publisher, and is everything between `urn:air:` and the next colon.
- `<name>` is the stable logical name the publisher assigns. Its internal structure is the publisher's: a publisher MAY use `/` or `.` to organize names, as in `urn:air:example.com:finance/trading/trader`.
- `<kind>` is an OPTIONAL single-component suffix describing the conceptual kind of resource, assigned by the publisher. This specification defines no vocabulary of kinds; an entry's `type` continues to say how to process it.

Colons separate only these three components, and neither `<name>` nor `<kind>` contains a literal colon. Both are otherwise drawn from the characters RFC 8141 permits in a namespace-specific string. `urn:air:example.com:weather-server`, `urn:air:example.com:engineering/code-review` and `urn:air:example.com:engineering/code-review:skill` are all valid; the last two are different identifiers.

Identifiers are compared as complete strings, case-sensitively and without normalization, kind included, so a registry MUST NOT strip or ignore `<kind>` when matching, deduplicating or filtering on `identifier`. This is AI Catalog's comparison rule, and it is stricter than RFC 8141 §3.1 equivalence, which ignores the case of `urn` and the NID and of percent-encoding hex digits; a registry MUST NOT substitute a generic URN equivalence function. So that one resource has one spelling, a publisher writes `urn:air:` in lowercase, SHOULD write `<publisher>` in lowercase, and writes percent-encodings with uppercase hex digits. A registry incorporating an entry under a publisher-authorized `urn:air` identifier MUST preserve it exactly, as AI Catalog's Catalog Projection requires.

An identifier written to the grammar ADR-0007 described, `urn:air:<publisher>:[<namespace>:]<agent-name>`, reads differently under this one. `urn:air:acme.com:finance:trader` is name `finance` and kind `trader`, and an identifier with more than three components after `urn:air:` is invalid. A publisher that used colon-separated namespaces SHOULD move the namespace into the name, as `urn:air:acme.com:finance/trader`.

Restricting the discovery identifier to this form, rather than allowing arbitrary URIs, provides fundamental architectural benefits for federated discovery:

1. **Nomenclature Stability (Immutable Noun vs. Mutable Location)**: Arbitrary URIs, particularly HTTP URLs, conflate the logical identity of a capability with its physical network location. The `urn:air:` identifier acts as an abstract, permanent contract; physical distribution and transport bindings are decoupled into the `url` or `data` term, allowing infrastructure to evolve without breaking client discovery, indexing, or orchestration code.
2. **Strict Separation of Concerns**: Federated registries require a stable primary key to index capabilities; zero-trust runtimes require dynamic cryptographic tokens (SPIFFE IDs, DIDs, X.509 certificates) to authenticate workloads. The `urn:air:` form cleanly decouples the searchable discovery handle from the security principal, allowing the discovery index and the security mesh to operate independently.
3. **Decentralized Trust and Authority Binding**: Mandating that `<publisher>` be a valid FQDN establishes a verifiable authority anchor. Registries extract the domain and cross-reference it with the `contributor` of a publisher manifest in `trustManifests` (§4.5.1); a workload that cannot produce a valid attestation issued by that domain is rejected, without a centralized naming committee.
4. **Search and Discovery Ergonomics (The @ Resolution Pattern)**: The fixed component boundaries let registries parse the publisher and the name deterministically (e.g. `Assistant@Acme`), enabling high-performance semantic filtering, aggregation, and conflict resolution (e.g. displaying `Assistant` with a verified `Acme` shield). When a display name is derived from the identifier, it is the entire `<name>`, taken verbatim without interpreting its internal structure, as AI Catalog's display-name resolution specifies.
5. **Cross-Network Uniqueness and Federation Scalability**: Domain-anchored URNs guarantee global uniqueness across federated registries without centralized registration, because domain names are already globally unique via the DNS root — eliminating collision risks when merging catalogs in auto or referrals federation modes.

The JSON-LD `@id` of an entry MAY be set to the same identifier (or to an IRI that resolves to the resource); when both are present they MUST denote the same resource.

## Appendix D: Formal Schema Definitions

To support automated validation, testing, and machine-readable compliance checking, this specification defines its own entry schema.

### D.1 The ARD Entry Schema

The ARD entry — its required terms, the value-or-reference rule, and the `trustManifests` envelope — is formally defined in JSON Schema (Draft 2020-12). Because ARD defines the ARD entry (§4), this schema is authoritative for it and does not derive from any catalog schema; the two evolve independently.

* **Authoritative schema**: [`spec/schemas/ard-entry.schema.json`](schemas/ard-entry.schema.json) — defines `ArdEntry` and `ArdManifest` (the `/.well-known/ard.json` document, and a document resolved at the equivalent name `/.well-known/ai-catalog.json`, §5.1).
* **Base context**: [`spec/schemas/ard.context.jsonld`](schemas/ard.context.jsonld) — the initial expansion context of §4.1, served at `https://agenticresourcediscovery.org/context/v1`.
* **Structural grammar (CDDL, RFC 8610)**: [`spec/schemas/ard.cddl`](schemas/ard.cddl), with [`spec/schemas/ai-catalog.cddl`](schemas/ai-catalog.cddl)

Note that the schema sets `additionalProperties: true` by design. Terms drawn from namespaces declared in an entry's `@context` (§4.1) are valid and become filter dimensions; a closed schema would defeat the extension mechanism. A trust manifest envelope is likewise open in the JSON Schema — ARD reads only `contributor` (§4.5). The CDDL grammar is narrower here: `trustManifests` reaches an entry through the unwrap of AI Catalog's `CatalogEntry` (§5.3.2), whose `TrustManifest` is a closed member list, so a manifest member AI Catalog does not name is admitted by this specification's authoritative schema and rejected by the grammar.

To validate an entry with AJV CLI:
```bash
npx ajv-cli validate -s spec/schemas/ard-entry.schema.json -d path/to/entry.json
```

### D.2 ARD Discovery Constraints

Beyond structural validity, conformance checks the following:

* `representativeQueries` is present and contains 2–5 examples (§4.2) — **warning**, not error: an entry that omits it or supplies a different count still validates structurally, but is flagged, since it will not be found by search.
* `displayName` is present (§4.2). An entry that omits it is conformant, so the absence is **informational** on a type whose artifact embeds a canonical name of its own, where step 2 of §4.2's resolution order can supply one, and a **warning** on any other type, where a consumer has nothing but step 3, the identifier's name component.
* Every element of `trustManifests` MUST carry `contributor` (§4.5.1), an **error** when one omits it: a manifest that omits it attributes its claims to nobody.
* The element whose `contributor` denotes the URN publisher domain is the entry's publisher manifest, as defined in §4.5.1 (the trust domain is the publisher domain itself, compared as lowercase A-labels; a subdomain does not align). Conformance names the contributor that denotes that domain, and reports an entry carrying no publisher manifest as **informational**, not an error: a conformance check runs no cryptographic verification, which §4.5.2 defers to the framework each manifest declares, and §4.5.1 requires a third-party manifest's claims to be treated as unverified rather than the entry treated as squatted. Whether to admit an entry whose publisher claim is unverified is the registry's decision under §4.5.2.
* A singular `trustManifest` is a **warning**, not an error: the term is `trustManifests` (§4.5), and an entry carrying the old member stays structurally valid (§D.1) but is not verified.
* A filter key is a term name, the derived key `publisher`, or a JSONPath query in the ARD Filter Path Profile (§5.3.1). Conformance validates a key's syntax: a key outside the profile is **informational**, since a registry MAY accept it, and the deprecated dot-path form is a **warning**. Conformance does not evaluate a key against an entry.
* `capabilities` are treated as structured filter tokens (§5.3.1).

### D.3 The Registry REST API Specification (OpenAPI)

The HTTP query interfaces (`POST /search`, `POST /explore`, and `GET /agents`) exposed by compliant Agent Registries are formally defined using the **OpenAPI 3.1.0 Specification** in YAML.

* **Authoritative Specification File**: [`spec/schemas/ard.openapi.yaml`](schemas/ard.openapi.yaml)

### D.4 Official Conformance Testing Tool

To simplify development and guarantee compliance, this repository provides an official, zero-dependency **Conformance Testing CLI Tool**. It allows publishers to test their entries and registry developers to validate their REST API servers.

* **Testing Tool Executable**: [`conformance/bin/conformance-test`](../conformance/bin/conformance-test)

#### Features:
* **Manifest validation mode**: Parses a JSON manifest, validates it against `ArdManifest` and each of its entries against `ArdEntry` (§D.1), and executes ARD's discovery constraints (§D.2) — URN formatting, value-or-reference enforcement, `representativeQueries` presence and sizing.
* **Publisher resolution mode**: Given a domain, performs the resolution of §5.1 — fetches `/.well-known/ard.json`, falls back to the equivalent name `/.well-known/ai-catalog.json`, and validates whatever it resolves.
* **Registry validation mode**: Probes live endpoints (`POST /search` and `GET /agents`), sends spec-compliant search requests, and validates status codes, pagination envelopes, relevance scores, and returned entries (§5.3.2).

## Acknowledgements

The authors thank the following people for their contributions and feedback, in alphabetical order.

- Amazon Web Services — Jeffrey Damick, Martin Ristov
- Cisco — Guillaume De Saint Marc, Karen Jaworski, Luca Muscariello, Ramiz Polic, Vijoy Pandey
- Databricks — Jonathan Keller, Vinod Marur
- GitHub — Evan Boyle, Jeremy Moseley, Meagan Cojocar, Trent Jones
- GoDaddy — Scott Courtney
- Google — Alan Blount, Antonio Gulli, Ines David, John Murray, Krishna Thota, Natasha Balasubramanian, Polong Lin, Rao Surapaneni, Sam Sharaf, Sampath Kumar Maddula, Srinivas Krishnan, Todd Segal
- Microsoft — Adam Zukor, Chelsea Carter, Dee Templeton, Jennifer Marsman, Kevin Scott, Lindsey Li, Lisa Jaloza, Miesha Baker, Ryan Nadel, Shelby Delano
- Nvidia — Aysen Ilkhabar
- Salesforce — Mariano Gonzales, Vijay Pandiarajan
- Snowflake — Baris Gultekin, Vivek Raghunathan
