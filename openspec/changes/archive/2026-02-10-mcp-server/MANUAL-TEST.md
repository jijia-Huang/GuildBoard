# Manual test (W5 / T6)

E2E is covered by `tests/test_mcp_integration.py`. For manual checks:

1. **Run the MCP server** (stdio transport):
   ```bash
   python -m server.main
   ```
   Or with env override: `GUILDBOARD_STORE_PATH=./my_tasks.json python -m server.main`

2. **Run all tests** (includes tool registration + single-store flow):
   ```bash
   pytest tests/test_mcp_integration.py tests/ -v
   ```
