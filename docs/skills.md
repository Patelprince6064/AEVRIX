# Skills System

## Overview

AEVRIX includes a skills marketplace where users can create, discover, and execute reusable skill definitions that combine agents, tools, and workflows.

## Implementation

- `backend/app/skills/registry.py` — `SkillRegistry` for CRUD and validation
- `backend/app/skills/definition.py` — `SkillDefinition` data model
- `backend/app/skills/validator.py` — `SkillValidator` schema validation
- `backend/app/skills/executor.py` — `SkillExecutor` runs skill definitions
- `backend/app/skills/discovery.py` — `SkillDiscovery` finds relevant skills
- `backend/app/skills/builtin/skills.py` — Built-in system skills

## Skill Model

A `SkillDefinition` includes:
- **name/slug**: Unique identifier
- **category**: Classification (automation, analysis, generation, research, etc.)
- **owner**: `system` (built-in) or `user`
- **configuration**: Agent type, tool requirements, input/output schemas
- **permissions**: Allowed/denied tools and agents
- **required_agents/tools**: Dependency declarations
- **workflow_id**: Optional linked workflow

## Skill Categories

- `automation` — Automated task execution
- `analysis` — Data and content analysis
- `generation` — Document and content generation
- `research` — Web and document research
- `communication` — Messaging and notifications
- `integration` — External service integration
- `custom` — User-defined

## Features

- **User Isolation**: System skills visible to all; user skills only to owner
- **Dependency Checking**: Validates required agents and tools exist
- **Permission Scoping**: Skills can restrict which tools/agents they use
- **Discovery**: Auto-suggests relevant skills based on task description
- **Built-in Skills**: System skills registered at startup
- **Validation**: Schema validation on registration and execution

## Configuration

- `MAX_SKILLS_PER_USER`: 50
- `MAX_SKILL_EXECUTIONS`: 200
- `SKILL_EXECUTION_TIMEOUT`: 600s
- `ENABLE_SKILL_DISCOVERY`: true
- `ENABLE_SKILL_AUTO_SELECT`: true
