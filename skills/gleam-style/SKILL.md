---
name: gleam-style
description: Use when writing or modifying Gleam code to follow personal style conventions. Applies to import organization, qualified access patterns, and constructor usage. Triggers on any Gleam file creation or modification.
---

# Gleam Style

Personal Gleam coding style conventions. Apply these when writing or modifying any `.gleam` file.

## Imports

### Rule: Qualify by Default

Do not destructure imports to pull in multiple types or values. Use the plain module import and qualify all references.

```gleam
// Bad: destructured imports
import acumen.{type AcmeError, type Context, type RegisteredKey}

// Good: plain import, qualified references
import acumen

fn build(ctx: acumen.Context, key: acumen.RegisteredKey) -> Result(Request(String), acumen.AcmeError) {
```

### Exception: Type Name Matches Module Name

When the type's PascalCase name matches the module name, import just that type to avoid redundant `module.Module` qualification.

```gleam
// Good: Order matches module "order"
import acumen/order.{type Order}

fn response(...) -> Result(#(Order, acumen.Context), acumen.AcmeError) {

// Good: Request matches module "request"
import gleam/http/request.{type Request}

// Good: Certificate matches module "certificate"
import kryptos/x509/certificate.{type Certificate}
```

Only import the matching type. Other types from the same module stay qualified:

```gleam
// Good: Certificate imported, Parsed qualified
import kryptos/x509/certificate.{type Certificate}

pub fn cert_id_from_certificate(cert: Certificate(certificate.Parsed)) -> ...
```

### Constructors: Always Qualified

Never import type constructors. Always use qualified access.

```gleam
// Bad
import gleam/option.{None, Some}

// Good
import gleam/option.{type Option}

option.Some(value)
option.None
```

This applies to all constructors — `option.Some`, `option.None`, `order.Ready`, `acumen.DnsIdentifier`, etc.

### Naming: Avoid Redundant Module Prefix in Type Names

When qualifying types, the module name already provides context. If a type name includes the module name as a prefix, the qualified form becomes redundant (e.g., `cli.CliOptions`). Rename the type to drop the prefix so qualified access reads naturally.

```gleam
// Bad: redundant — reads as "cli CLI Options"
pub type CliOptions { CliOptions(...) }
// Usage: cli.CliOptions

// Good: reads as "cli Options"
pub type Options { Options(...) }
// Usage: cli.Options
```

This applies when defining types in your own modules. If a type name would stutter when qualified, rename it:

| Module | Bad type name | Good type name | Qualified usage |
|---|---|---|---|
| `cli` | `CliOptions` | `Options` | `cli.Options` |
| `server` | `ServerConfig` | `Config` | `server.Config` |
| `auth` | `AuthError` | `Error` | `auth.Error` |

Note: This does **not** apply to types from third-party packages you don't control, or when the prefix adds genuine disambiguation (e.g., `TestFailure` in `test_failure` is fine since it matches the module name and uses the exception rule).

### Quick Reference

| Module last segment | Type name | Match? | Import style |
|---|---|---|---|
| `order` | `Order` | Yes | `import acumen/order.{type Order}` |
| `challenge` | `Challenge` | Yes | `import acumen/challenge.{type Challenge}` |
| `request` | `Request` | Yes | `import gleam/http/request.{type Request}` |
| `option` | `Option` | Yes | `import gleam/option.{type Option}` |
| `supervision` | `ChildSpecification` | No | `import gleam/otp/supervision` + `supervision.ChildSpecification` |
| `acme_client` | `Config` | No | `import acme_example/acme_client` + `acme_client.Config` |
| `wisp` | `Request` | No | `import wisp` + `wisp.Request` |
| `certificate` | `Parsed` | No | qualify as `certificate.Parsed` |
