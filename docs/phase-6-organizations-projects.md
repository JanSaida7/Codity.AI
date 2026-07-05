# Phase 6 - Organizations & Projects

## Goal

Implement the tenancy and project management boundaries of the Distributed Job Scheduler. This includes:
- **Organization CRUD**: Multi-tenant boundaries.
- **Organization Members & Roles**: Adding, listing, updating, and removing members with Role-Based Access Control (RBAC).
- **Project CRUD**: Grouping job queues and configurations within organizations.

---

## Access Control & RBAC Policy

Access control is scoped at the organization level:
1. **Membership Check**: A user must be a member of the organization (exists in the `organization_members` table) to read organizations, projects, queues, or jobs.
2. **Write Actions (Admins & Owners)**:
   - Creating projects, updating/deleting projects, and updating/deleting organizations require the user to have either the `admin` or `owner` role.
   - Managing organization memberships (adding, updating roles, removing members) requires `admin` or `owner` role.
3. **Owner Access**: The user set in `owner_user_id` of the `organizations` table is treated as the organization owner.

---

## Proposed REST API Endpoints

### Organizations
- `POST /organizations`: Create an organization (slug must be globally unique). Automatically adds creator as `admin` member.
- `GET /organizations`: List all organizations the current user belongs to.
- `GET /organizations/{org_id}`: Get details of a specific organization.
- `PATCH /organizations/{org_id}`: Update organization details (name, slug). (Admin/Owner only).
- `DELETE /organizations/{org_id}`: Delete an organization and all its data. (Owner only).

### Members
- `POST /organizations/{org_id}/members`: Add a user by email to the organization. (Admin/Owner only).
- `GET /organizations/{org_id}/members`: List all members of the organization.
- `PATCH /organizations/{org_id}/members/{user_id}`: Update a member's role. (Admin/Owner only).
- `DELETE /organizations/{org_id}/members/{user_id}`: Remove a member from the organization. (Admin/Owner only).

### Projects
- `POST /organizations/{org_id}/projects`: Create a project under an organization (slug must be unique within the organization).
- `GET /organizations/{org_id}/projects`: List all projects inside an organization.
- `GET /projects/{project_id}`: Retrieve a project by its ID.
- `PATCH /projects/{project_id}`: Update project details (name, slug). (Admin/Owner only).
- `DELETE /projects/{project_id}`: Delete a project. (Admin/Owner only).

---

## Architecture Flow

```mermaid
graph TD
    User([Authenticated User]) --> |Token| AuthDep[get_current_user]
    AuthDep --> |User Model| Route[API Endpoint]
    Route --> |Inject| OrgService[OrganizationService / ProjectService]
    OrgService --> |Role check| RBAC[RBAC Validation]
    RBAC --> |Valid| OrgRepo[OrganizationRepository / ProjectRepository]
    OrgRepo --> |SQL| DB[(PostgreSQL)]
```

---

## File Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── organizations.py    # [NEW] Organization & Member endpoints
│   │   │   └── projects.py         # [NEW] Project endpoints
│   │   └── schemas/
│   │       ├── organizations.py    # [NEW] Org validation schemas
│   │       └── projects.py         # [NEW] Project validation schemas
│   ├── repositories/
│   │   ├── organization_repository.py # [NEW] CRUD queries for Org & Members
│   │   └── project_repository.py      # [NEW] CRUD queries for Projects
│   ├── services/
│   │   ├── organization_service.py    # [NEW] Org and RBAC logic
│   │   └── project_service.py         # [NEW] Project CRUD validation logic
│   ├── dependencies.py             # [MODIFY] Register new services & repos
│   └── main.py                     # [MODIFY] Register new routes in FastAPI factory
└── tests/
    ├── unit/
    │   └── test_services/
    │       ├── test_organization_service.py # [NEW] Unit tests for Org RBAC logic
    │       └── test_project_service.py      # [NEW] Unit tests for Project logic
    └── integration/
        ├── test_organizations_api.py        # [NEW] Integration tests for Org endpoints
        └── test_projects_api.py             # [NEW] Integration tests for Project endpoints
```

---

## Verification Plan

### Automated Tests
1. **Unit Tests**:
   - `test_create_organization_adds_owner_as_member`
   - `test_read_organization_requires_membership`
   - `test_update_organization_requires_admin_role`
   - `test_create_project_slug_must_be_unique_in_org`
2. **Integration Tests**:
   - End-to-end flow creating an organization, adding members, checking roles, creating/updating projects, and validating error conditions.

Run test command:
```bash
pytest tests/unit/test_services/test_organization_service.py tests/integration/test_organizations_api.py
```
