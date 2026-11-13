---
name: lustre-reviewer
description: Review Lustre 5.x code (Model/Msg/update/view/effects/components) for idiomatic MVU patterns. Use when reviewing Lustre or Gleam frontend code, auditing a Lustre SPA's state shape, evaluating message-type design, checking effect handling, or assessing component vs view-function choices. Triggers on "review this Lustre code", "audit my Model/Msg", "is this Lustre idiomatic", and proactively after writing or modifying Lustre code (`lustre.application`, `lustre.component`, `Effect(Msg)`, `update`/`view` functions, `event.emit`, `modem.*`, etc.).
---

# Lustre 5.x Code Review

Review Lustre 5.x code against the patterns in this guide and suggest improvements. The goal is **making impossible states impossible at every layer**, naming messages by **what happened** (not what to do), and respecting the MVU runtime's purity contract.

This skill complements `gleam-reviewer` — that skill covers general Gleam style; this one covers Lustre-specific architecture (Model shape, Msg vocabulary, effects, components, server components). Run both when reviewing a Lustre app.

## Workflow

1. **Identify the runtime entry points.** Look for `lustre.application`, `lustre.simple`, `lustre.element`, and `lustre.component` calls. For each, locate its `Model`, `Msg`, `init`, `update`, and `view`.
2. **Audit the Model first.** State shape drives everything. Walk the categories under [Model Shape](#model-shape) before reading `update`.
3. **Audit Msg.** Read every variant. Check naming, granularity, and nesting. See [Message Design](#message-design).
4. **Audit `update`.** Check effect usage, recursive dispatch, page/Msg routing. See [Effects and `update`](#effects-and-update).
5. **Audit `view` and components.** Check whether components are justified vs. plain view functions. See [Components vs View Functions](#components-vs-view-functions).
6. **Check cross-cutting concerns.** Routing/page model, forms, IDs, Server Component compatibility.
7. **Report findings** with quoted code, the issue, and the fix — one section per category, severity-ordered.

## Model Shape

The Model is the entire app state at one moment. Every flag, every Option, every parallel field is a chance to drift into nonsense. Push representable states down toward valid states with sum types and disciplined wrappers.

### Make impossible states impossible

When two fields can disagree, they shouldn't be two fields. Tabs with `active: Bool` per tab can have zero or two active tabs at once — the right shape is `Tabs(active: TabId, others: List(TabId))`.

The compiler-enforced "exactly one" or "exactly one of N" check is the whole point. Apply this rule **recursively** down the model.

### Boolean blindness

Flag any record with **two or more `Bool` fields**, especially when one is `loading`, `submitting`, `error`, or `success`. The cardinality argument is decisive: 4 booleans = 16 representable states; valid states usually number 3–5. Replace with a sum type.

```gleam
// 🚫 Bad: 16 representable states, ~4 valid
pub type Model {
  Model(loading: Bool, error: Option(String), data: Option(List(Post)), submitted: Bool)
}

// ✅ Good: exactly 4 states, all valid
pub type Model {
  Model(posts: WebData(List(Post)))
}
```

Flag a single `Bool` if it's *correlated* with other state — e.g., `loading: Bool` next to `data: Option(_)`.

### Replace `Option(Result(_, _))` and `Maybe (Result e a)` with `RemoteData`

Async data is one of four states: not asked, in flight, failed, or succeeded. Use:

```gleam
pub type RemoteData(error, value) {
  NotAsked
  Loading
  Failure(error)
  Success(value)
}

pub type WebData(value) = RemoteData(rsvp.Error, value)
```

If the app shows the previous value while reloading, add `Refreshing(value)`. Flag any `Option(Result(_, _))` modeling async — that's the same shape with extra invalid states.

### Replace `Option(X)` where the absence has meaning

`Option(X)` is suspect on a Model field. Ask: *why* is it absent?

- "Not yet loaded" → `RemoteData`/`WebData`.
- "User hasn't entered yet" → `FieldState` (see [Forms](#forms)).
- "Genuinely optional and irrelevant when missing" → `Option` is fine.

A pile of `Option`s on the same record almost always means a sum type is hiding.

### Page state belongs in a sum type

For multi-page apps, model the page as a sum type that **owns its sub-state**:

```gleam
pub type PageModel {
  LoginPage(LoginModel)
  PostsListPage(PostsListModel)
  PostEditPage(Id(Post), PostEditModel)
  NotFoundPage
}

pub type Model {
  Model(session: Session, page: PageModel, ...)
}
```

Flag flat top-level fields like `current_page: Page` alongside `posts: List(Post)`, `editor: EditorState`. The valid combinations are tiny; representable combinations are huge. Move per-page fields into the matching variant.

State that survives navigation (session, cached data, flash messages) lives at top-level Model — *not* inside any `PageModel` variant.

### Permissions and capabilities, not flags

`is_admin: Bool` lets every site forget the check. Make capability evidence a value:

```gleam
pub opaque type AdminCapability { AdminCapability }
pub fn try_admin(user: User) -> Result(AdminCapability, Nil)
pub fn delete_post(_: AdminCapability, id: Id(Post)) -> Effect(Msg)
```

Now `delete_post` *can't be called* without evidence. Flag `is_admin: Bool`, `permissions: List(String)`, role bools, and similar.

### IDs: phantom types, not strings

```gleam
pub opaque type Id(entity) { Id(String) }
pub type User
pub type Post
pub fn post_id(s: String) -> Id(Post) { Id(s) }
```

`Id(User)` and `Id(Post)` are distinct types at zero runtime cost. Flag `String` IDs in function signatures, message payloads, and Model fields. The point is to make `delete_post(user.id)` a compile error.

Caveat: phantom parameters can't be branched on at runtime. They're for compile-time discipline only.

### Opaque types as boundaries

For domain values with invariants — non-empty strings, validated emails, ranges, money — use `pub opaque type` with smart constructors that can fail. The rest of the codebase trusts the type. Flag exposed constructors for validated values.

### No closures or non-serialisable handles in Model

Storing `fn() -> Effect(Msg)` (or anything similar) in the Model breaks debug tooling, hot-reload, and any future migration to a Server Component (where Model crosses the wire in spirit). Store the *data* and reconstruct the closure at use site.

## Message Design

`Msg` is the union of every event the runtime can deliver. Read the type and you should see the entire app's surface area.

### Subject-Verb-Object naming

Messages name **what happened**, not what to do.

| Pattern | Use for | Example |
|---|---|---|
| `User<Verb><Object>` | direct user actions | `UserClickedSaveButton`, `UserTypedInEmail(String)` |
| `Backend<Verb><Result>` | server callbacks | `BackendReturnedPosts(Result(List(Post), HttpError))` |
| `Router<Verb><Object>` | navigation | `RouterChangedRoute(Route)` |
| `Browser<Verb><Object>` | DOM/window events | `BrowserResizedWindow(Int, Int)`, `BrowserClosedTab` |
| `<Subsystem>Returned*` | non-HTTP async results | `LocalStorageReturnedKey(Result(String, Nil))` |
| `<Subsystem>Fired` | timer/interval | `TimerFired`, `IntervalTicked` |
| `<Page>PageMsg(child.Msg)` | nested message wrapping | `PostsPageMsg(posts.Msg)` |
| `<Component>Emitted<Event>` | child component CustomEvents | `EditorEmittedSave(SaveData)` |

Flag action-style names: `Save`, `LoadPosts`, `SetEmail(String)`, `Tick`, `Increment`, `Update(field, value)`. Reframe as user/system intent.

The benefits compound: causality is encoded in the name (you don't have to ask "who dispatches this?"), the type reads as a spec, refactoring is mechanical.

### Distinguish user-initiated from effect callbacks

Scanning the Msg type should reveal which messages start a flow vs. complete one. User-initiated messages carry intent (`UserClicked*`, `UserTypedIn*`); effect callbacks carry results (`BackendReturned*`, `*Fired`). Mixing the two conventions in one type makes the file harder to read.

### Granularity

- **Too fine**: `UserPressedKeyA`, `UserPressedKeyB`, etc. — collapse to `UserPressedKey(KeyEvent)`.
- **Too coarse**: `Update(Model)` — passing whole models defeats MVU; flag and re-architect.

Heuristic: a message captures **one user/world intention**. "User typed in the name field" is one. "User submitted the form" is another. The handler in `update` figures out the consequences.

### Default to a flat `Msg`; nest when it hurts

Default: one `pub type Msg` per running runtime, all variants at the top level. You read the type, you see the app.

Switch to nested (`PostsPageMsg(posts.Msg)`) when:
- a sub-page has more than ~10 messages of its own, **and**
- it has its own update file, **and**
- you've genuinely felt the friction.

Pre-emptive nesting (one `Msg` per page from day one) is a smell. Flag `pub type Msg { PageAMsg(...) | PageBMsg(...) }` in a small app where each child has 1–3 variants.

When nested, wire child messages via `element.map` in the view and `effect.map` in `update`:

```gleam
case msg, model.page {
  PostsPageMsg(child_msg), PostsListPage(child_model) -> {
    let #(new_child, child_eff) = posts.update(child_model, child_msg)
    #(
      Model(..model, page: PostsListPage(new_child)),
      effect.map(child_eff, PostsPageMsg),
    )
  }
}
```

```gleam
case model.page {
  PostsListPage(m) -> posts.view(m) |> element.map(PostsPageMsg)
}
```

### Child-to-parent communication: pick the right pattern

Three options. They are not interchangeable.

**(A) Lifted child returns a triple `(Model, Effect, OutMsg)`** — for nested MVU pages inside the same runtime. Verbose but obvious.

**(B) Pass message constructors down ("teach me how to message")** — for **view functions** (not `lustre.component`). The child takes `on_save: fn(SaveData) -> parent_msg` as an argument. This is Feldman's preferred pattern in "Scaling Elm Apps."

**(C) `event.emit` + `event.on(name, decoder)`** — for `lustre.component` boundaries (Custom Element, Server Component, embedded Web Component). Emits a real DOM CustomEvent the parent decodes:

```gleam
// child
event.emit("saved", json.object([#("id", json.string(model.id))]))

// parent
my_form.element([
  event.on("saved", {
    use id <- decode.subfield(["detail", "id"], decode.string)
    decode.success(FormSavedItem(id))
  }),
])
```

**Flag**:
- Using `event.emit` between a parent and a *view function* (not a component) — that's option (C) misapplied; use (B).
- Hand-rolled "lift `Msg` through a callback prop" inside a `lustre.component` — use (C).
- Mixing all three in one app without a stated rule.

Default: view functions → (B). Same-runtime nested MVU → (A). `lustre.component` → (C).

### Server Component message versioning

When the app runs as a Server Component, `Msg` is internal to the server — no wire versioning needed. **But** events emitted to clients via `event.emit` / `server_component.emit` are public API. Treat them like RPC: include a `version` field in payloads, decode defensively, never break consumers. Flag emitted events with no version field in any non-trivial app.

For full-stack apps using a `shared` package with the same Gleam types on both sides, the type *is* the wire format. Type changes recompile both sides.

## Effects and `update`

`Effect(msg)` describes side-effectful work as **data**. The runtime owns the loop. `update` and `view` must be **pure**.

### Purity contract

Flag any FFI call, IO, randomness, time read, or `dispatch` in `update` or `view`. They belong in `effect.from`.

```gleam
// 🚫 Bad: mutating/IO inside update
fn update(model, msg) {
  case msg {
    UserClickedSave -> {
      io.println("saving")  // side effect in update
      let _ = local_storage.set("foo", "bar")  // ditto
      #(model, effect.none())
    }
  }
}

// ✅ Good: side effects returned as values
fn update(model, msg) {
  case msg {
    UserClickedSave -> #(model, save_to_local_storage(model))
  }
}

fn save_to_local_storage(model: Model) -> Effect(Msg) {
  effect.from(fn(dispatch) {
    let _ = local_storage.set("foo", model.value)
    dispatch(LocalStorageReturnedSave(Ok(Nil)))
  })
}
```

### Don't dispatch from `update` recursively

If `MsgA` should "also do MsgB's work", **extract the work into a function both branches call**. Recursive `update(MsgB, ...)` calls obscure causality and break time-travel debug tools.

```gleam
// 🚫 Bad
case msg {
  UserClickedSubmit -> update(model, BackendShouldSave)
  BackendShouldSave -> ...
}

// ✅ Good
case msg {
  UserClickedSubmit -> save(model)
  BackendShouldSave -> save(model)
}

fn save(model: Model) -> #(Model, Effect(Msg)) { ... }
```

### Effect composition

- `effect.batch([a, b, c])` to fire several at once.
- `effect.map(child_effect, ParentMsg)` to lift a child's effect.
- `effect.none()` for "no work."

Flag homemade dispatch loops or "pseudo-effects" returning `Nil` and calling `dispatch` directly outside `effect.from`.

### `effect.from` vs. `before_paint` / `after_paint`

`effect.from` runs *after* `update` returns and *before* the next `view`. Don't read freshly rendered DOM in it — use `effect.before_paint` (read DOM, dispatch, second render before paint) or `effect.after_paint` (after browser paint).

**Server Component note**: `before_paint` and `after_paint` are no-ops server-side. Code that *might* run as a Server Component must not depend on them.

### Subscriptions

Lustre has no separate subscription concept. Subscriptions are `effect.from` closures that register listeners and return a cancel function. Be deliberate about where they live in the effect graph (typically returned from `init` or from a specific `update` branch that "starts subscribing").

## Components vs View Functions

A Lustre **component** is a *full nested MVU application* compiled to a Custom Element with shadow DOM, attribute observation, lifecycle, and configuration list. They are a **real cost** — boilerplate, type ceremony, runtime overhead, and a wire boundary if Server-rendered.

### Default: view function. Reach for component only when justified

Use `lustre.component` only when you need:
- (a) DOM/Web-Component encapsulation (shadow DOM, scoped styles).
- (b) A Server Component runtime.
- (c) A portable Custom Element shipped to non-Lustre pages.
- (d) Attribute/property observation from outside Gleam.
- (e) Form-associated custom element behavior (`form_associated`, `on_form_reset`, etc.).

**Flag** `lustre.component` used to "encapsulate" a button, a tab strip, a list row, or any UI that's only consumed inside the same Lustre runtime. View functions compose, type-check, and test better.

### Slots use the standard Web Components mechanism

Children render `html.slot([...], [...])` (with optional `attribute.name("header")` for named slots); parents insert children with `attribute.attribute("slot", "header")`. Flag hand-rolled "children" props (a `children: List(Element(msg))` in the component's attributes) when a slot would do.

### Component public surface = attributes in, events out, slots for children

Borrow Halogen's discipline: when reviewing a component, ask "what is its public surface?" The answer is its attributes (input), its emitted events (output), and its slots (children). Make those small and stable. Internal `Msg` can be opaque.

Flag components that expose internal Msg types or model shapes through their config — that's the encapsulation leaking.

## Routing

Lustre's official router companion is `modem` (`hayleigh-dot-dev/modem`). Idiomatic shape:

```gleam
pub type Route {
  Login
  PostsList
  PostEdit(Id(Post))
  NotFound
}

fn on_url_change(uri: Uri) -> Msg {
  RouterChangedRoute(parse_route(uri))
}
```

Flag:
- Stringly-typed routes (`current_path: String` in Model).
- Mixing routing and page-state ownership — routing produces a `Route`, then the `update` for `RouterChangedRoute` swaps `PageModel` variants and runs the page's init effect.
- Top-level page state that isn't owned by a `PageModel` variant (see [Page state belongs in a sum type](#page-state-belongs-in-a-sum-type)).

## Forms

Forms are where most "stringly-typed" and "boolean-blind" patterns hide. Two principles dominate:

### Parse, don't validate

The result of validation is a **more-precise type**, not a `Bool`. Flag `validate_email(String) -> Bool`. Replace with `parse_email(String) -> Result(Email, EmailError)` where `Email` is `pub opaque`.

### Model fields with `FieldState`

Every form field has up to four states: pristine, editing (raw string), invalid (raw + error), valid (raw + parsed). Encode them:

```gleam
pub type FieldState(parsed, error) {
  Pristine
  Editing(raw: String)
  Invalid(raw: String, error: error)
  Valid(raw: String, parsed: parsed)
}

pub type SignupForm {
  SignupForm(
    email: FieldState(Email, EmailError),
    password: FieldState(Password, PasswordError),
    submission: RemoteData(SignupError, User),
  )
}
```

Submit can only build a typed request when every field is `Valid(_, parsed)`:

```gleam
fn try_submit(form: SignupForm) -> Result(SignupRequest, Nil) {
  case form.email, form.password {
    Valid(_, email), Valid(_, password) -> Ok(SignupRequest(email, password))
    _, _ -> Error(Nil)
  }
}
```

Flag:
- `dirty: Bool`, `touched: Bool`, `submitted: Bool` parallel to a field — that's `FieldState` collapsed wrong.
- A separate `errors: Dict(String, String)` next to fields — errors live with their field.
- Submit handlers that re-validate — by the time you submit, `Valid(_, _)` already proved validity.

## Records, Sub-Models, and File Splits

### Nested record vs flat record vs sum type

A decision flowchart:

```
Is this state mutually exclusive in time with other state?
├─ YES → sum type (variant of Model or PageModel)
└─ NO
   │
   Does this cluster of fields get touched together by the same handful of update branches?
   ├─ YES → nested record (sub-Model)
   └─ NO  → flat field on Model
```

Every `Bool` and `Option` should make you ask: "can I express this as a variant of a sum type that includes the related fields?" The answer is "yes" more often than people admit.

### Don't split files pre-emptively

Flag a per-page split into `model.gleam`, `msg.gleam`, `update.gleam`, `view.gleam` for a page that fits in one file. Keep them together until the file actually hurts. Split by **feature/data structure**, not by abstract role. ("The Life of a File" — pain is the trigger, not size.)

A `posts/` folder with `posts.gleam` containing Model + Msg + update + view, and `posts/edit.gleam` with the editor sub-page, is more idiomatic than `model.gleam` + `msg.gleam` siblings.

## Anti-Pattern Catalog

Flag any of these on sight.

> 🚫 **Boolean blindness in Model**
> ```gleam
> pub type Model { Model(loading: Bool, error: Option(String), data: Option(List(Post))) }
> ```
> Use `WebData(List(Post))`.

> 🚫 **Action-style messages**
> ```gleam
> pub type Msg { SaveTodo | LoadPosts | SetEmail(String) }
> ```
> → `UserClickedSaveTodoButton`, `BackendReturnedPosts(...)`, `UserTypedInEmail(String)`.

> 🚫 **Recursive `update`**
> ```gleam
> UserClickedSubmit -> update(model, BackendShouldSave)
> ```
> Extract a function. Both branches call it.

> 🚫 **Component for code organisation**
> `lustre.component` to encapsulate a button or a tab view. Use a view function until you have a real reason for component boundaries.

> 🚫 **Stringly-typed IDs**
> ```gleam
> fn delete_post(id: String) -> Effect(Msg)
> ```
> Use `Id(Post)`. Catches `delete_post(user.id)` at compile time.

> 🚫 **Validation without parsing**
> ```gleam
> fn validate_email(s: String) -> Bool
> ```
> Return `Result(Email, EmailError)` where `Email` is opaque.

> 🚫 **Closure in Model**
> Storing `fn() -> Effect(Msg)` in the model. Breaks debug, breaks Server Component migration, breaks reload. Store the data, reconstruct at use site.

> 🚫 **Pre-emptive file split**
> `model.gleam` / `msg.gleam` / `update.gleam` / `view.gleam` for a single feature. Keep them together until pain. Split by feature/data structure.

> 🚫 **Nested-component OutMsg between view functions**
> Reaching for `event.emit` between a parent and a child *view function*. `event.emit` is for component boundaries (Custom Element, Server Component). For same-runtime view functions, pass message constructors as parameters.

> 🚫 **FFI / IO in `update` or `view`**
> Side effects belong in `Effect(Msg)`. `update` and `view` must be pure.

> 🚫 **Wide `Option` clusters**
> Multiple `Option` fields on the same record almost always hide a sum type. Especially when several are mutually exclusive in time.

> 🚫 **`current_page: Page` flat next to per-page fields**
> Use a `PageModel` sum type that owns sub-state.

## Review Output

For each issue found:
1. Quote the problematic code (file:line where possible).
2. Name the anti-pattern category and explain *why* it's a problem (cardinality, purity, encapsulation, etc.).
3. Show the suggested fix with concrete Gleam code.
4. Note follow-on benefits (compile-time check, debug tooling, Server Component portability) where relevant.

Group findings by severity:
- **Critical**: purity violations in `update`/`view`, recursive `update`, closures in Model, security/permission bools.
- **Architectural**: Model-shape issues (boolean blindness, missing `RemoteData`/`FieldState`, flat page state), Msg-naming antipatterns, misplaced components.
- **Style**: pre-emptive splits, missing slot usage, nesting `Msg` too early, missing capability evidence.

End with a one-paragraph summary of the most important change to make first.
