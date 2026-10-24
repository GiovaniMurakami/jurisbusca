"""Fachada do servidor MCP."""

from tjsp_cjsg.infra.mcp.servidor import Session, consult, handle, main, resolve_token, serve

__all__ = ["Session", "consult", "handle", "main", "resolve_token", "serve"]

if __name__ == "__main__":
    main()
