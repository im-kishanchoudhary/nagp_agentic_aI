"""MCP server for Sunrise Hostel: serves the four tools over stdio. Run with: python -m hostel_mcp.server"""
from mcp.server.fastmcp import FastMCP

from hostel_mcp import booking_tools, kitchen_tools

mcp = FastMCP("sunrise-hostel")

for tool in (booking_tools.get_my_booking, booking_tools.request_stay_change,
             kitchen_tools.get_kitchen_info, kitchen_tools.place_order):
    mcp.tool()(tool)

if __name__ == "__main__":
    mcp.run()
