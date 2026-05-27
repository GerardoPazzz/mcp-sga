# MCP Server for SAP S/4HANA User Management

MCP server that provides tools to interact with SAP S/4HANA on-premise system for user management, role assignment, and user registration.

## Features

- **Query User Information** - Get user details from SAP
- **List Available Roles** - View all configured SAP roles
- **Search Roles** - Find roles by keyword (MM, SD, FI, PP, CO)
- **Assign Role** - Assign a role to an existing user
- **Register User** - Create new user with role assignment

## Requirements

- Python 3.11+
- SAP S/4HANA system with OData services:
  - `ZSGA_USER_DETAILS_300_SRV`
  - `ZSGA_USER_ASSIGN_ROLE_300_SRV`

## Installation

```bash
pip install -e .
```

## Configuration

Create a `.env` file based on `.env.example`:

```env
SAP_HOST=your_sap_host
SAP_PORT=443
SAP_USERNAME=your_sap_username
SAP_PASSWORD=your_sap_password
SAP_CLIENT=300
SAP_SSL_CERT=/path/to/cert.pem  # Optional, uses system CA if empty
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `SAP_HOST` | SAP S/4HANA hostname | Yes |
| `SAP_PORT` | SAP port (default: 443) | Yes |
| `SAP_USERNAME` | SAP username | Yes |
| `SAP_PASSWORD` | SAP password | Yes |
| `SAP_CLIENT` | SAP client (default: 300) | No |
| `SAP_SSL_CERT` | Path to SSL certificate | No |

## Usage

### Start MCP Server

```bash
python __main__.py
```

### Start with Inspector (for testing)

```powershell
.\tst.ps1
```

Then open http://localhost:6274 in your browser.

## Available Tools

### query_user

Query SAP user details by username.

```json
{
  "username": "gerardo"
}
```

Returns user address information (Full Name, Email, Phone, City, Country, Region).

---

### list_roles

List all available SAP roles.

```json
{
    'S4_MM_USER',
    'S4_PM_USER',
    ...
}
```

Returns all configured roles with their IDs, names, and descriptions.

---

### search_roles

Search for roles by keyword.

```json
{
  "query": "MM module access",
  "top_k": 3
}
```

Keywords supported: mm, material, purchase, vendor, sd, sales, distribution, fi, finance, accounting, financial, pp, production, planning, co, controlling, cost

---

### assign_role

Assign a role to an existing SAP user.

```json
{
  "username": "GERARDO",
  "role_id": "S4_MM_USER",
  "start_date": "20260527",
  "end_date": "20260601"
}
```

Dates must be in YYYYMMDD format.

---

### register_user

Create a new user or assign a role using the same OData endpoint. Internally identical to `assign_role`, but semantically intended for new user registration.

```json
{
  "username": "NEWUSER",
  "role_id": "S4_SD_USER",
  "start_date": "20260527",
  "end_date": "20260601"
}
```

## Configured Roles

| Role ID | Module | Description |
|---------|--------|-------------|
| `S4_MM_USER` | MM | Materials Management - purchase orders, vendors, inventory |
| `S4_SD_USER` | SD | Sales and Distribution - sales orders, pricing, shipping |
| `S4_FI_USER` | FI | Financial Accounting - accounts payable/receivable, general ledger |
| `S4_PP_USER` | PP | Production Planning - work orders, routings, capacity planning |
| `S4_CO_USER` | CO | Controlling - cost centers, internal orders, profit center accounting |

## Error Handling

The server returns structured error messages:

```json
{
  "error": "RoleNotFound",
  "details": "El rol 'S4_MM_USER' no existe en el sistema SAP"
}
```

| Error Type | Description |
|------------|-------------|
| `ConnectionError` | Cannot connect to SAP system |
| `AuthenticationError` | Invalid SAP credentials |
| `AuthorizationError` | Insufficient permissions |
| `UserNotFound` | User does not exist |
| `RoleNotFound` | Role does not exist in SAP |
| `RoleAlreadyAssigned` | Role already assigned to user |
| `CSRFError` | CSRF token validation failed |

## Connecting to AI Agents

### Claude Code

Add to `~/.config/claude-code/mcp_settings.json`:

```json
{
  "mcpServers": {
    "sga": {
      "command": "python",
      "args": ["__main__.py"],
      "cwd": "/path/to/mcp-sga"
    }
  }
}
```

### Claude Desktop

Add to `~/.claude/mcp_settings.json`:

```json
{
  "mcpServers": {
    "sga": {
      "command": "python",
      "args": ["__main__.py"],
      "cwd": "/path/to/mcp-sga"
    }
  }
}
```

### VS Code Copilot Chat

Use the MCP extension configuration to add the server.

## License

©ITSystems - All rights reserved