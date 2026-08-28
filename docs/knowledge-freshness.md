# Knowledge Freshness

## Overview

Detects stale knowledge and prefers fresh sources for time-sensitive queries.

## Signals

- `created_at`: When knowledge was created
- `updated_at`: When knowledge was last updated
- `expires_at`: When knowledge expires
- `freshness_score`: Computed freshness rating

## Behavior

- Time-sensitive queries prefer fresh sources
- Old information not treated as current without verification
- Stale knowledge flagged but not auto-deleted
