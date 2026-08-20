"""Timezone-aware current time and date retrieval tool."""
from datetime import datetime, timezone
from typing import Any, Dict
import zoneinfo

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema

# Common country / region / shorthand aliases
TIMEZONE_ALIASES = {
    "india": "Asia/Kolkata",
    "ist": "Asia/Kolkata",
    "kolkata": "Asia/Kolkata",
    "delhi": "Asia/Kolkata",
    "mumbai": "Asia/Kolkata",
    "usa": "America/New_York",
    "us": "America/New_York",
    "est": "America/New_York",
    "edt": "America/New_York",
    "pst": "America/Los_Angeles",
    "pdt": "America/Los_Angeles",
    "cst": "America/Chicago",
    "cdt": "America/Chicago",
    "mst": "America/Denver",
    "mdt": "America/Denver",
    "uk": "Europe/London",
    "london": "Europe/London",
    "gmt": "Europe/London",
    "bst": "Europe/London",
    "paris": "Europe/Paris",
    "berlin": "Europe/Berlin",
    "tokyo": "Asia/Tokyo",
    "japan": "Asia/Tokyo",
    "jst": "Asia/Tokyo",
    "sydney": "Australia/Sydney",
    "australia": "Australia/Sydney",
    "singapore": "Asia/Singapore",
    "dubai": "Asia/Dubai",
    "uae": "Asia/Dubai",
    "utc": "UTC",
}


class CurrentTimeTool(BaseTool):
    """Tool for obtaining current date, time, and UTC offset across timezones."""

    name = "current_time"
    description = "Get current date, time, day of the week, and UTC offset for any timezone or location."
    permission_level = PermissionLevel.SAFE
    category = "utility"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="timezone",
                    type="string",
                    description="IANA timezone name or region alias (e.g. 'Asia/Kolkata', 'India', 'UTC', 'America/New_York', 'Europe/London'). Default is 'UTC'.",
                    required=False,
                    default="UTC",
                )
            ],
        )

    def _resolve_tz(self, tz_name: str) -> zoneinfo.ZoneInfo:
        clean = tz_name.strip().lower()
        resolved_name = TIMEZONE_ALIASES.get(clean, tz_name.strip())
        return zoneinfo.ZoneInfo(resolved_name)

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        tz_input = arguments.get("timezone", "UTC") or "UTC"

        try:
            tz = self._resolve_tz(tz_input)
            now = datetime.now(tz)

            output = {
                "timezone": tz.key,
                "current_time": now.strftime("%I:%M:%S %p"),
                "current_date": now.strftime("%Y-%m-%d"),
                "day_of_week": now.strftime("%A"),
                "iso_datetime": now.isoformat(),
                "utc_offset": now.strftime("%z"),
            }

            return ToolResult.ok(
                tool_name=self.name,
                output=output,
                metadata={"requested_tz": tz_input, "resolved_tz": tz.key},
            )
        except zoneinfo.ZoneInfoNotFoundError:
            return ToolResult.fail(
                tool_name=self.name,
                code="TIMEZONE_NOT_FOUND",
                message=f"Timezone '{tz_input}' was not recognized. Please use an IANA timezone such as 'Asia/Kolkata', 'America/New_York', or 'UTC'.",
            )
        except Exception as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="TIME_ERROR",
                message=f"Failed to fetch time for '{tz_input}': {str(e)}",
            )
