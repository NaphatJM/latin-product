# Product and system specification

## Product scope

People find room ideas on Pinterest and other posts but often have to search separately for the products and work out whether they fit. This planner lets them arrange products from multiple online retailers and local shops in a model of their own room, save the layout and share where the products can be bought. Juddesk is a reference for arranging real products and sharing the resulting design. [Juddesk](https://www.juddesk.com/)

The current deliverable is a proof of concept (PoC) for demonstration and feasibility, with Sign in with Google and authorized fixtures. There are no live customers or transactions.

| Actor | Access |
| --- | --- |
| Team operator | Deactivate accounts, curate product listings and 3D models, approve fixtures, and seed starter templates. |
| Signed-in demo user | Create, edit and save private room projects, publish a layout or reusable template, copy a shared design, and use the simulated cart and checkout. |
| Guest with a share link | Open the published design and its product list. Follow store links or contact a shop. Sign in to copy or edit a design or use checkout. |
| Service worker | Access assigned job inputs and outputs under scoped credentials. |

### Core journeys

1. Sign in and create a room project. Enter dimensions for an empty room, choose a template, or select an approved photo fixture for a labeled mock empty room shell through the job queue.
2. Drag in catalog products, move and rotate them, then save and reopen the layout. Browse products by style and templates by style and room type.
3. Generate a shareable image or publish a link to a saved design with its product list. A guest can view the link, and a signed-in user can copy the design into a separate private project.
4. Follow a store's product link or contact the shop directly, or add products from different shops to one cart. Simulate immediate payment and show one clearly labeled demo confirmation. The future service would order and track items bought through it. Orders made directly with a shop stay with that shop.

Rectangular rooms are the main PoC case. An L-shaped room exercises non-rectangular geometry. Additional shapes are subject to OQ-006. Real payments, supplier orders, fulfillment, collaborative editing and production launch are outside the PoC. GLB remains an internal asset format. User-facing GLB export is a follow-on candidate pending confirmation.

## Requirements

MUST marks a required PoC outcome. SHOULD marks a recommendation with an explainable exception. MAY marks discretionary behavior within authorized scope. Requirements describe intended behavior. Proposed wire and storage details remain subject to the named design gates.

| ID | Requirement | Feature specification |
| --- | --- | --- |
| FR-001 | Participants MUST be able to sign in with Google and sign out. The first successful Google sign-in creates a local participant account. Designated operators MUST be able to deactivate accounts. Account deactivation MUST invalidate product access on subsequent requests. | [authentication](specs/authentication.md) |
| FR-002 | An active user MUST be able to create and list private projects and attach one verified room image to each reconstruction request. The service MUST reject corrupt, unsupported and oversized inputs before processing. | [projects-and-uploads](specs/projects-and-uploads.md) |
| FR-003 | A valid submission MUST create a durable asynchronous job. The owner MUST be able to view state and stage, request cancellation, and retry a failed job. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| FR-004 | The public PoC MUST publish a validated, labeled mock empty room shell from an approved fixture through the durable job flow. Real reconstruction has separate acceptance. Existing movable furniture is excluded from the reconstructed scene. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| FR-005 | The editor MUST support inspection, selection, move, rotate, drag from the curated product catalog, remove, and undo or redo within the editing session. | [scene-editor](specs/scene-editor.md) |
| FR-006 | The owner MUST be able to save and reopen the latest revision. The system MUST reject saves based on a stale revision and preserve the user's unsaved changes in the editor. | [scene-editor](specs/scene-editor.md) |
| FR-007 | Deferred. Owner download of a GLB built from a specified saved revision. | [glb-export](specs/glb-export.md) |
| FR-008 | A signed-in user MUST be able to start an empty room by entering dimensions and choosing its shape. The PoC MUST exercise a rectangle and an L-shaped layout. | [projects-and-uploads](specs/projects-and-uploads.md) |
| FR-009 | The PoC MUST offer team-curated real products from multiple sources, including online and local shops. Placeable products MUST have dimensions, an approved 3D representation, style metadata and at least one source URL or shop contact. | [catalog-and-templates](specs/catalog-and-templates.md) |
| FR-010 | A signed-in user MUST be able to start from a template and share their own saved layout as a reusable template. Templates MUST support style and room type. | [catalog-and-templates](specs/catalog-and-templates.md) |
| FR-011 | The owner MUST be able to generate a shareable image and publish a guest-viewable link with a product list and source links or contacts. Copying a design MUST create a separate private project for an authenticated user. | [sharing](specs/sharing.md) |
| FR-012 | A signed-in user MUST be able to add products from multiple shops to one cart, simulate immediate payment and see one demo confirmation without a charge or supplier order. | [mock-checkout](specs/mock-checkout.md) |
| NFR-001 | The system MUST check account state and ownership on every private resource operation, including URL issuance. | [authentication](specs/authentication.md) |
| NFR-002 | External AI processing MUST use authorized PoC fixtures or, for pilot user data, a provider approved for the data and recorded user consent. The system MUST minimize outbound data and prevent unapproved disclosure. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-003 | Background processing MUST tolerate duplicate dispatch and worker loss, reclaim expired work, and reuse valid compatible checkpoints on retries. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-004 | The PoC MUST keep paid inference disabled and handle exhausted quota without issuing an unauthorized call. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-005 | The Real AI feasibility review MUST require measured results for required local stages on the target RTX 4060 Laptop GPU with 8 GB VRAM or a separately approved alternative. Operations MUST be able to observe queue wait, stage duration, failures, quota and GPU memory. | [reconstruction-jobs](specs/reconstruction-jobs.md) |
| NFR-006 | The editor MUST expose editable object names and essential actions through keyboard-accessible controls outside the canvas. Job status changes MUST have accessible text. The PoC MUST verify browser and scene performance against approved budgets. | [scene-editor](specs/scene-editor.md) |
| NFR-007 | The system MUST enforce private storage, validated file boundaries, scoped expiring URLs and an approved retention and deletion schedule. | [projects-and-uploads](specs/projects-and-uploads.md) |

[Business rules](docs/BUSINESS-LOGIC.md) govern state and conflicts. [Test plan](plans/TEST-PLAN.md) supplies acceptance cases and end-to-end traceability.

## Confirmed decisions

| ID | Decision |
| --- | --- |
| DEC-001 | Current target is a PoC with Google OpenID Connect authentication and owner-scoped projects. Public exposure requires release approval. Anyone with a published link can view it. Arranging products, copying layouts and using the cart or checkout require sign-in. |
| DEC-002 | Public PoC photo jobs use approved fixtures and a labeled mock result. Real processing follows separate approval and acceptance. Provider approval and data minimization apply before any outbound call. A future pilot with real user media also requires recorded prior user consent. |
| DEC-003 | Photo reconstruction publishes an empty room shell. Start with rectangular rooms and support L-shaped and other layouts within the PoC geometry scope. |
| DEC-004 | A room is one design project. Start from entered dimensions, a template or a photo. Owners can share images and links, and users can share their own layouts as templates. |
| DEC-005 | The team curates product listings from multiple online and local shops. Users can follow or contact the original seller independently, or use the combined cart. The future managed-order service tracks only orders made through the platform. |
| DEC-006 | Checkout demonstrates immediate payment and one confirmation using mock data. The PoC has no live customers, live payments or supplier order placement. |
| DEC-007 | Existing Django scaffold is the backend starting point. |
| DEC-008 | The owner approved implementing and checking Scene v1 for the existing PoC scope. Keep rectangle and L-shape manual rooms, Y-up, metres and XYZ Euler radians. Catalog instances use their recorded size. Integrated browser conformance remains a TASK-02 deliverable. |
| DEC-009 | The owner approved a synthetic input and empty-shell pair for local Mock Photo, matched by the verified input SHA-256, and the local job limits in the TASK-05 design. Hosted limits and public release remain separate approvals. |
| DEC-010 | A verified source upload with no associated job expires 24 hours after verification. Retain protected scene and job artifacts while referenced and apply the existing seven-day rule to job sources. |

## Assumptions

| ID | Assumption | Validation |
| --- | --- | --- |
| ASM-001 | A curated fixture set can represent typical demo room photos. | Review representative rectangular and non-rectangular fixtures in TASK-01. |
| ASM-002 | Licensed, dimensioned models for a small hand-curated set of products are adequate for the demo. | Review source coverage and fixtures in TASK-11. |
| ASM-003 | An approximate shell is useful for layout exploration if the editor identifies its scale as uncalibrated. | Verify the photo-to-editor journey in TASK-09. |

## Open questions and gates

| ID | Decision needed | Gate |
| --- | --- | --- |
| OQ-001 | Which exact models, versions, providers and fallback are approved after quality, license, quota, data processing and hardware checks? | TASK-01 before external inference. |
| OQ-002 | What upload byte/pixel bounds, scene budgets, browser matrix, fixture pass criteria and job latency targets apply to the PoC? | TASK-02 and the public demo release checks for web limits. TASK-01 for Real AI fixture and runtime budgets. |
| OQ-003 | Apply the public PoC retention schedule in IMPLEMENTATION_PLAN.md. Confirm remaining deletion and consent withdrawal details for future pilot data and external processors. | Before using future pilot images. TASK-03 authentication can proceed independently. |
| OQ-004 | Confirm job limits against hosted load and record the separate Real AI profile. DEC-009 sets the local Mock Photo profile. | TASK-10 for public Mock Photo. TASK-06 for Real AI. |
| OQ-005 | Which host, storage and network topology will the PoC demo use? | TASK-10 before deployment. |
| OQ-006 | Which room categories, additional shapes, wall openings and manual dimension controls are needed? Is photo scale calibration in scope? | Before finalizing room and scene contracts. Rectangular and L-shaped demo fixtures are the proposed starting set. |
| OQ-007 | Should the product support finding similar items from a Pinterest image or link, and should users download GLB? | Product follow-on decision. |
| OQ-008 | What is the team’s approved product metadata and asset usage policy, and should templates have a browsable public gallery? | Before expanding external availability. Link-only guest viewing is the PoC baseline. |
| OQ-009 | How should real payment, wholesale pricing if any, fulfillment, stock and returns work? | Before any live commerce. |

## Risks

| ID | Risk | Control |
| --- | --- | --- |
| R-001 | Required stages exceed 8 GB or the laptop becomes unavailable. | Stage benchmarks, isolated runtime, heartbeat and validated execution alternative. |
| R-002 | Provider quotas, access, quality or licenses prevent usable output. | Measure representative requests, review terms, disable paid inference and require explicit provider approval. |
| R-003 | Generated geometry changes architectural details or implies inaccurate dimensions. | Fixture review, manifest validation and an uncalibrated label. |
| R-004 | Private photos reach unintended recipients. | Ownership, consent, private storage, restricted egress and lifecycle rules. |
| R-005 | Duplicate work, stale saves or partial publishing corrupt state. | Transactional publication, fenced leases and optimistic revision checks. |

## Failure behavior

Reject invalid media before job execution. Distinguish worker wait, provider wait and terminal failure in status. Keep a prior published scene available when a later job fails. Return a conflict for stale saves. Keep the manual and template paths usable when reconstruction is unavailable. A failed simulated payment keeps the cart available for retry. Record sanitized errors and offer the actions defined in the relevant feature specification.
