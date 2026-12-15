[TOC]

# UDM delegated administration and authorization

This document describes the integration, enforcement responsibilities, and security considerations of attribute-based access control (ABAC) in Univention Directory Manager (UDM).
It focuses on UDM-specific behavior rather than the implementation of the authorization engine.

For Cerbos policy architecture, the DSL, contextual roles, action names, CEL conditions, policy generation, testing, and upstream issues, see [UDM Authorization using Cerbos](README-authorization-cerbos.md).

## Documentation and release status

Delegated administration was integrated into UDM in [Bug #58432](https://forge.univention.org/bugzilla/show_bug.cgi?id=58432).
The user-facing documentation is available in [Delegative Administration](https://docs.software-univention.de/ext-delegative-administration/5.2/en/).

**Since UCS 5.2-8, the Cerbos-based authorization backend is included in UDM.** The former external Univention Guardian authorization stack has been removed.
The **Local Guardian** remains available in parallel for a transitional period.
This document uses *authorization backend* when the distinction does not matter; *Cerbos* and *Local Guardian* refer to the specific implementations.

The former Guardian Management API, PostgreSQL policy store, permission/capability registration, and OPA/Rego integration are **not** part of the Cerbos-based UDM implementation.
Historical concerns that applied only to that stack have been removed from this document.

## Architecture

Historically, UDM relied predominantly on LDAP ACLs for authorization.
Delegated administration adds object- and property-level authorization evaluated by UDM against a configured backend.

```text
                  User
                    |
          +---------+----------+
          |                    |
          v                    v
         UMC               UDM REST API
          |                    |
          +---------+----------+
                    |
                    v
              UDM (PEP)
          actor, target, action
              /         \
             v           v
   Authorization      privileged LDAP
    backend (PDP)      connection
   Cerbos or local          |
     Guardian               v
             |            OpenLDAP
             v
      ALLOW / DENY
             |
             v
    UDM enforces access,
    filters objects/properties
```

Cerbos is the **Policy Decision Point (PDP)**.
UDM is the **Policy Enforcement Point (PEP)**: it constructs authorization requests, interprets decisions, filters results, and prevents unauthorized changes.
Cerbos itself does not query LDAP or enforce object access.
The Local Guardian is an alternative authorization implementation during the transition; it does not change UDM's enforcement responsibilities.

### Activation and backend selection

Authorization is enabled at the service and LDAP-connection level.
Relevant UCR settings include:

```bash
ucr set directory/manager/web/delegative-administration/enabled=true
ucr set directory/manager/rest/delegative-administration/enabled=true
```

The selected backend is configured through `directory/manager/delegative-administration/guardian`.

UDM CLI historically has not enabled the delegated-administration checks by default; do not assume that every invocation path enforces the same checks merely because the REST API or UMC has been configured.

The REST API supports exclusions via `directory/manager/rest/delegative-administration/excluded-users/.*`, for accounts that must bypass delegated administration (for example, specific administrative or internal accounts).
Such exemptions are security-sensitive; keep them narrow and review them when deploying new services.
*TODO*: Verify whether an equivalent exception is needed for UMC as well.
*TODO*: implement the same for `directory/manager/rest/delegative-administration/excluded-groups/.*`

## Authorization policies and roles

Authorization is expressed in a **UDM-specific DSL** (`*.policy` files).
The DSL is compiled into Cerbos Resource Policies and Role Policies.
UDM modules ~and extended attributes~ can be discovered during generation; policies must be regenerated when the relevant configuration changes.

The default roles include:

- **Domain Administrator:** broad permissions for supported UDM operations, subject to global safeguards.
- **Domain User:** restricted access to the user's own object.
- **Self Service Profile:** restricted modification of the user's profile properties.
- **Organizational Unit Administrator:** administration of permitted objects under assigned LDAP positions.
- **Helpdesk Operator:** selected user-management operations, typically scoped by position.
- **Linux OU Client Manager:** selected computer-related operations, typically scoped by position.

Customers can define additional roles and policies.
Contextual role assignments may restrict the same role to more than one LDAP position.
The representation, example DSL grants, role aggregation, and effective property permissions are documented in [UDM Authorization using Cerbos](README-authorization-cerbos.md).

The Cerbos generator provides `generate` and `test` subcommands (`univention-udm-authorization-policies`).

The `generate` command creates the complete Cerbos policy tree, packages it as a `tar.gz` archive, and registers the bundle in LDAP for automatic distribution to all nodes in the domain.
The generated policy tree is deployed as a coherent unit; generated YAML should not be edited manually.

For paths, options, bundled tests, and policy layout, see the Cerbos README and the command's `--help` output.

## UDM authorization API and LDAP integration

The `univention.admin.authorization.Authorization` integration adds authorization behavior to UDM's LDAP connection.
Its key entry points include:

```python
Authorization.enable(get_privileged_connection_callback)
Authorization.inject_ldap_connection(user_connection)

lo.authz.is_search_allowed(lo, module, filter_str, search_base, scope)
lo.authz.is_receive_allowed(obj)
lo.authz.is_create_allowed(obj)
lo.authz.is_modify_allowed(obj)
lo.authz.is_rename_allowed(obj)
lo.authz.is_move_allowed(obj, destination)
lo.authz.is_remove_allowed(obj)
lo.authz.filter_search_results(lo, results)
lo.authz.filter_object_properties(obj)
```

The exact signatures of individual methods may evolve; refer to the implementation.

### Ordinary and privileged LDAP connections

`lo` is the caller's regular UDM LDAP connection.
`lo.authz` provides the authorization methods; `lo.authz_connection` exposes a privileged LDAP connection for operations that UDM has authorized independently.

**Using `lo.authz_connection` bypasses the caller's LDAP ACLs.** It is not a generally safe replacement for `lo`.
An extension must perform the relevant authorization checks before privileged access, including for all affected objects and properties.
Merely receiving an ALLOW result for one object-level action does not authorize unrelated reads, referenced objects, or side effects.

Use the regular `lo` object for UDM object construction, module initialization, and APIs that must retain the user's authorization context.
Privileged LDAP reads such as `get()`, `getAttr()`, `search()`, and `searchDn()` must never be exposed directly to the caller without the necessary authorization and filtering.
The same applies to writes, moves, renames, and deletes.

For example, LDAP search wrappers such as `lo.search_filtered(...)` and `lo.search_dn_filtered(...)` are intended for authorization-aware use.
Extensions implementing their own `lookup()` logic must not silently bypass these controls.

### Enforcement in object operations

Object creation, modification, renaming, moving, deletion, and retrieval require checks at the appropriate points in the UDM object lifecycle.
Read permissions determine whether an object can be returned; separate property permissions determine which properties may be returned.
Write permissions must be checked for the properties actually changed, including conditions on proposed new values.

UDM hooks, module-specific pre/post methods, and reference updates can perform additional LDAP operations.
Authorization must cover these side effects as well.
In particular, checks that run *before* `_ldap_pre_create()` or `_ldap_pre_modify()` may not capture defaults or other state changes added by these methods.
A successful authorization of the initial request does not automatically authorize all subsequent changes.

### Search and information disclosure

Object `search` and `read` are separate concepts: permission to perform or formulate a search is not equivalent to permission to read every result.
Search-filter properties may need their own `search` authorization.
See [Search authorization](README-authorization-cerbos.md#search-authorization-design-and-unresolved-work) for the current design and unresolved work.

When a caller cannot see an LDAP object or search base, UDM must avoid disclosing its existence through differences in return values, exceptions, error messages, or timing.
In particular, an inaccessible or nonexistent search base may require LDAP-compatible `noObject` behavior, while an authorized search returning no visible objects yields an empty result set.
Security also depends on correctly interpreting search bases, filters, scopes, and DN equivalence.

Authorization of the LDAP search itself does not replace per-result object and property filtering.
This applies especially to user-controlled filters, custom `lookup()` implementations, tree views, and helpers that return only DNs.

## Requirements and security considerations

Delegated administration must authorize **UDM object types and properties**, not simply map every permission to LDAP attributes.
The design supports role-based and contextual access, including position restrictions and conditional decisions based on current and proposed object values.
LDAP ACLs remain relevant elsewhere in UCS, but are not the sole enforcement mechanism for delegated UDM access.

The following requirements and risks remain relevant regardless of whether Cerbos or the Local Guardian evaluates the policy:

### Security-sensitive properties and values

Policy authors must explicitly consider properties such as `guardianRoles`, `guardianInheritedRoles`, `guardianMemberRoles`, `password`, `serviceSpecificPassword`, `uidNumber`, `gidNumber`, `primaryGroup`, `groups`, `shell`, `unixhome`, `overridePWLength`, `overridePWHistory`, and `homeSharePath`.

It is not sufficient to restrict access only to the property name.
Some permissions depend on **which value** is being assigned, for example preventing privilege escalation via role membership, membership in `Domain Admins`, privileged user IDs, or unsafe filesystem paths.
The DSL supports CEL conditions on values; see the [Cerbos developer documentation](README-authorization-cerbos.md) for the available abstractions and limitations.

Wildcard property grants make extensible UDM modules manageable, but newly installed or customer-defined extended attributes may introduce sensitive data.
Default policies and customer overrides should be reviewed whenever module schemas or property semantics change.

### Multiple roles and restrictive property signals

The intended property model combines positive permissions (`read`, `write`, `search`) with restrictive signals (`none`, `readonly`, `writeonly`).
UDM computes the effective permission from the actions allowed by the backend; the restrictive signals are **not** equivalent to a Cerbos `EFFECT_DENY` rule.

A principal can have several roles, including contexts at different LDAP positions.
A restrictive signal from one role can interact with a positive grant from another.
This is a deliberate area for regression tests and security review; it must not be assumed that the broadest role always wins.
Details and unresolved multi-role scenarios are documented in [UDM Authorization using Cerbos](README-authorization-cerbos.md).

### Modified objects and incomplete representations

Pay particular attention to:

- UDM modules with custom `lookup()`, `open()`, or `hasChanged()` implementations.
- Pseudo-properties and state generated dynamically by hooks or module methods.
- Modifications with no properties that UDM recognizes as changed.
- Changes to references or group memberships that the caller cannot fully read. Returning a filtered value and then writing it back may accidentally remove hidden members or references.
- Moves and renames, for which authorization of both source and destination may be required.
- Mixed search results and non-UDM LDAP entries without a reliable module representation.

The authorization model must not rely on every extension correctly calling one convenience method.
When developing or reviewing extensions, inspect all privileged LDAP access paths and their side effects.

### LDAP tree semantics and denial behavior

An LDAP directory is hierarchical.
Authorization for an object does not automatically imply visibility of every parent container, and visibility of a parent does not imply access to every descendant.
Directory-tree navigation and LDAP search-base checks must handle this distinction without exposing hidden objects or creating inconsistent parent/child views.

DN comparisons must use LDAP-aware semantics, not raw string matching.
Equivalent DNs may differ in case, escaping, whitespace, or attribute formatting.
Cerbos uses an LDAP DN-aware CEL extension for position checks; see the [Cerbos README](README-authorization-cerbos.md).

### Availability and performance

The Cerbos backend replaces the former multi-service Guardian/OPA/management stack with an authorization service that evaluates generated policies.
Unlike the original Guardian, which was deployed as a central service, Cerbos runs locally on every node, eliminating the central authorization service as a single point of failure and improving availability and performance by avoiding network round trips to a central instance.
It nonetheless adds a service dependency and network calls to some UDM operations.
Timeouts, failed evaluations, policy-deployment consistency, and resource exhaustion must be handled safely: an unavailable authorization service must not accidentally grant permissions.

Searches and object retrieval can require checks on many objects and properties.
Performance therefore depends on batching and limiting action counts, as well as avoiding unnecessary data conversion and LDAP lookups.
The [Cerbos README](README-authorization-cerbos.md) documents the action/resource limits and their related upstream issues.

### Search performance compared to Local Guardian

The following measurements compare the execution time of UDM search operations using Local Guardian and the Cerbos-based authorization backend.

| Authorization backend | UMC | UDM REST API |
|---|---:|---:|
| Delegated administration disabled | 0.133 s | 0.242 s |
| Local Guardian | 0.212 s | 0.597 s |
| Cerbos-based Guardian | 0.934 s | 3.186 s |
| Cerbos vs. Local Guardian | **4.41×** | **5.34×** |
| Cerbos vs. disabled | **7.02×** | **13.17×** |

Compared to Local Guardian, Cerbos introduced an additional latency of **0.722 seconds for UMC** and **2.589 seconds for the UDM REST API**.

These measurements represent end-to-end search execution times, including LDAP access, UDM processing, and authorization checks, rather than isolated policy evaluation times.
They are indicative rather than statistically rigorous benchmark results.

The results demonstrate that search performance remains an important optimization target.

### Testing and extension guidance

The generated Cerbos policy bundle can include policy tests, and the generator provides a `test` command for running packaged regression tests and tests against the local policy configuration.
This is particularly important when customer policies, modules, or extended attributes change.
See [Test infrastructure](README-authorization-cerbos.md#test-infrastructure).

Third-party UDM modules, hooks, and syntax classes remain part of the trusted enforcement surface.
Their developers must verify object, property, search, and value checks and include negative tests for information disclosure and privilege escalation.
Cerbos policy tests alone cannot establish that the UDM/LDAP enforcement layer is secure; service-level integration tests remain necessary.

## Remaining work

The main ongoing work is **UDM-specific**, not a revival of the former Guardian platform:

- Complete and verify search authorization, including base visibility, filter-property permissions, LDAP-compatible errors, and denial-of-service safeguards.
- Ensure consistent enforcement across all UDM frontends, custom module implementations, hooks, and privileged LDAP operations.
- Test multi-role interactions with restrictive property signals, customer overrides, and privileged role assignments.
- Cover modifications whose actual LDAP side effects are determined after initial authorization checks.
- Exercise large installations with many extended attributes and ensure policy generation and evaluation remain within configured limits.
- Maintain predictable behavior and clear diagnostics when the authorization backend is unavailable.

For detailed implementation status, trade-offs, upstream proposals, and examples, refer to [README-authorization-cerbos.md](README-authorization-cerbos.md).
