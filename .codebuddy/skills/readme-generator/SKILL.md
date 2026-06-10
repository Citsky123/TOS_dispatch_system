---
name: readme-generator
description: Use when generating a README.md for a project - scans project structure, dependencies, and config to produce a polished README
---

# README Generator

Generates a complete, polished README.md by scanning your actual project structure, dependencies, and code. No placeholder text or generic filler — every line is derived from what actually exists in the repo.

## How to use

Tell me: "Generate a README for this project"

I will:
1. Scan the project directory structure
2. Read package files (package.json, pyproject.toml, Cargo.toml, etc.) to detect language, framework, and dependencies
3. Check for .env.example, Dockerfiles, CI config, test directories
4. Generate a README with only the sections that apply

## README structure

- **Project title and description** — derived from package metadata
- **Tech stack** — languages, frameworks, key dependencies
- **Installation** — based on actual package manager and scripts
- **Usage** — from scripts section in package files
- **Environment variables** — from .env.example if present
- **Docker** — only if Dockerfile exists
- **Testing** — only if test directories/configs exist
- **CI/CD** — only if CI configs are found
- **Contributing** — if CONTRIBUTING.md or .github exists

## Rules

- Skip any section that has no evidence in the codebase
- Never use placeholder or "TODO" text
- If a README already exists, read it first to preserve manually written content
- No badges by default (only if explicitly requested)
