#!/usr/bin/env bash
# Context gate for the vibe-coding-project skill.
# Usage: bash context-gate.sh <slug> [--ui] [--dev] [--root /path/to/repo]

set -u

usage() {
  cat <<'USAGE'
Usage:
  bash context-gate.sh <slug> [--ui] [--dev] [--root /path/to/repo]

Options:
  --ui    Require a complete design.md (use for UI-related work)
  --dev   Require plan.md and docs/oss-survey.md (use before implementation)
  --root  Explicit project root; default is the current Git worktree

Exit codes:
  0  Context gate passed
  1  Missing files, conflicting facts, placeholders, or invalid branch
USAGE
}

slug=""
want_ui=0
want_dev=0
project_root=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --ui)
      want_ui=1
      ;;
    --dev)
      want_dev=1
      ;;
    --root)
      shift
      if [ "$#" -eq 0 ]; then
        echo "ERROR: --root requires a path" >&2
        usage >&2
        exit 1
      fi
      project_root="$1"
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    -*)
      echo "ERROR: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
    *)
      if [ -n "$slug" ]; then
        echo "ERROR: only one slug is allowed" >&2
        usage >&2
        exit 1
      fi
      slug="$1"
      ;;
  esac
  shift
done

if [ -z "$slug" ]; then
  usage >&2
  exit 1
fi

case "$slug" in
  *[!a-z0-9-]*|[-]*)
    echo "ERROR: slug must contain only lowercase letters, digits, and hyphens, and must not start with a hyphen" >&2
    exit 1
    ;;
esac

if [ -n "$project_root" ]; then
  if ! cd "$project_root" 2>/dev/null; then
    echo "ERROR: cannot enter project root: $project_root" >&2
    exit 1
  fi
else
  if git_root=$(git rev-parse --show-toplevel 2>/dev/null); then
    cd "$git_root" || exit 1
  else
    echo "ERROR: current directory is not a Git worktree; use --root or initialize Git" >&2
    exit 1
  fi
fi

errors=0
ok() {
  printf 'PASS  %s\n' "$1"
}
fail() {
  printf 'FAIL  %s\n' "$1"
  errors=$((errors + 1))
}
warn() {
  printf 'WARN  %s\n' "$1"
}

require_file() {
  if [ -f "$1" ]; then
    ok "file exists: $1"
  else
    fail "missing file: $1"
  fi
}

require_heading() {
  file="$1"
  heading="$2"
  if [ ! -f "$file" ]; then
    fail "cannot check heading '$heading': missing $file"
  elif grep -qE "^## ${heading}[[:space:]]*$" "$file"; then
    ok "$file -> ## $heading"
  else
    fail "$file -> missing ## $heading"
  fi
}

check_open_questions() {
  file="$1"
  if [ ! -f "$file" ]; then
    return
  fi
  if ! awk '
    BEGIN { in_questions = 0; bad = 0; found = 0 }
    /^## Open Questions[[:space:]]*$/ { in_questions = 1; next }
    /^## / { if (in_questions) in_questions = 0 }
    in_questions && /Q-[0-9][0-9][0-9]/ {
      found = 1
      if ($0 !~ /^- \[[ x]\] Q-[0-9][0-9][0-9] \|/ || $0 !~ /Owner:/ || $0 !~ /Blocking:/ || $0 !~ /Next:/) {
        print "invalid open question line: " $0
        bad = 1
      }
    }
    END { exit bad ? 1 : 0 }
  ' "$file"; then
    fail "$file -> every Q-xxx must include Owner:, Blocking:, and Next:"
  else
    ok "$file -> Open Questions contract"
  fi
}

printf 'Project root: %s\n' "$(pwd)"
printf 'Active slug:  %s\n' "$slug"
printf 'UI gate:      %s\n' "$([ "$want_ui" -eq 1 ] && echo enabled || echo disabled)"
printf 'Dev gate:     %s\n' "$([ "$want_dev" -eq 1 ] && echo enabled || echo disabled)"
printf '\n'

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  fail "not inside a Git worktree"
else
  ok "inside a Git worktree"
fi

active_count=$(find specs -type f -name .active 2>/dev/null | wc -l | tr -d ' ')
if [ "$active_count" = "1" ]; then
  ok "exactly one active spec"
else
  fail "expected exactly one active spec, found ${active_count:-0}"
  find specs -type f -name .active 2>/dev/null | sed 's/^/      /'
fi

active_file=$(find specs -type f -name .active 2>/dev/null | sed -n '1p')
if [ -n "$active_file" ]; then
  active_slug=$(basename "$(dirname "$active_file")")
  if [ "$active_slug" = "$slug" ]; then
    ok "requested slug matches active spec: $slug"
  else
    fail "requested slug '$slug' does not match active slug '$active_slug'"
  fi
fi

spec_dir="specs/$slug"
spec_file="$spec_dir/spec.md"
design_file="$spec_dir/design.md"
decisions_file="$spec_dir/decisions.md"
plan_file="$spec_dir/plan.md"
tasks_file="$spec_dir/tasks.md"
handoff_file="$spec_dir/handoff.md"
phase_file="$spec_dir/.phase"

if [ -d "$spec_dir" ]; then
  ok "spec directory exists: $spec_dir"
else
  fail "missing spec directory: $spec_dir"
fi

require_file "$spec_dir/.active"
require_file "$phase_file"
require_file "AGENTS.md"
require_file "$spec_file"
require_file "$decisions_file"
require_file "$tasks_file"
require_file "$handoff_file"
require_heading "AGENTS.md" "不可变约定"
require_heading "AGENTS.md" "共享事实源与上下文接力"
if grep -q 'handoff\.md' AGENTS.md 2>/dev/null; then
  ok "AGENTS.md mentions handoff.md"
else
  fail "AGENTS.md must require a handoff.md writeback"
fi

phase=""
if [ -f "$phase_file" ]; then
  phase=$(tr -d '[:space:]' < "$phase_file")
  case "$phase" in
    requirements|oss|design|plan|mvp|testing|bugfix|delivery)
      ok "valid phase: $phase"
      ;;
    "")
      fail "empty phase file: $phase_file"
      ;;
    *)
      fail "invalid phase '$phase'; expected requirements|oss|design|plan|mvp|testing|bugfix|delivery"
      ;;
  esac
fi

need_design=0
if [ "$want_ui" -eq 1 ]; then
  need_design=1
fi
if [ "$phase" = "design" ]; then
  need_design=1
fi
if [ "$need_design" -eq 1 ]; then
  require_file "$design_file"
fi

need_plan=0
if [ "$want_dev" -eq 1 ]; then
  need_plan=1
fi
case "$phase" in
  mvp|testing|bugfix|delivery) need_plan=1 ;;
esac
if [ "$need_plan" -eq 1 ]; then
  require_file "$plan_file"
  require_file "docs/oss-survey.md"
fi

if [ -f "$spec_file" ]; then
  spec_heading_count=$(grep -c '^## ' "$spec_file")
  if [ "$spec_heading_count" = "5" ]; then
    ok "spec.md has exactly five level-2 sections"
  else
    fail "spec.md must have exactly five level-2 sections; found $spec_heading_count"
  fi
  require_heading "$spec_file" "Problem"
  require_heading "$spec_file" "Requirements"
  require_heading "$spec_file" "Acceptance Criteria"
  require_heading "$spec_file" "不做清单"
  require_heading "$spec_file" "自动化边界"
fi

if [ -f "$design_file" ] && [ "$need_design" -eq 1 ]; then
  require_heading "$design_file" "UX Goal"
  require_heading "$design_file" "Information Architecture"
  require_heading "$design_file" "Screen Inventory"
  require_heading "$design_file" "Interaction States"
  require_heading "$design_file" "Visual Guidelines"
  require_heading "$design_file" "Accessibility"
  require_heading "$design_file" "Design Acceptance"
  require_heading "$design_file" "Open Questions"
  check_open_questions "$design_file"
fi

if [ -f "$plan_file" ] && [ "$need_plan" -eq 1 ]; then
  plan_heading_count=$(grep -c '^## ' "$plan_file")
  if [ "$plan_heading_count" = "7" ]; then
    ok "plan.md has exactly seven level-2 sections"
  else
    fail "plan.md must have exactly seven level-2 sections; found $plan_heading_count"
  fi
  require_heading "$plan_file" "数据层"
  if grep -qE '^## (核心业务层|评测层)$' "$plan_file"; then
    ok "$plan_file -> ## 核心业务层 or ## 评测层"
  else
    fail "$plan_file -> missing ## 核心业务层 or ## 评测层"
  fi
  require_heading "$plan_file" "执行层"
  require_heading "$plan_file" "异常层"
  require_heading "$plan_file" "展示层"
  require_heading "$plan_file" "改进产物层"
  require_heading "$plan_file" "风险层"
fi

if [ -f "$decisions_file" ]; then
  require_heading "$decisions_file" "Decision Log"
  require_heading "$decisions_file" "Open Questions"
  check_open_questions "$decisions_file"
fi

if [ -f "$tasks_file" ]; then
  require_heading "$tasks_file" "Task Board"
  require_heading "$tasks_file" "Definition of Done"
  if grep -q '^## Blockers' "$tasks_file"; then
    ok "$tasks_file -> ## Blockers"
  else
    warn "$tasks_file has no ## Blockers section; add it if this phase has blockers"
  fi
fi

if [ -f "$handoff_file" ]; then
  require_heading "$handoff_file" "Current State"
  require_heading "$handoff_file" "Work Completed"
  require_heading "$handoff_file" "Files Changed"
  require_heading "$handoff_file" "Verified Evidence"
  require_heading "$handoff_file" "Decisions Changed"
  require_heading "$handoff_file" "Open Questions"
  require_heading "$handoff_file" "Next Actions"
  require_heading "$handoff_file" "Reading Order"
  check_open_questions "$handoff_file"
fi

placeholder_files="AGENTS.md $spec_file $decisions_file $tasks_file $handoff_file"
if [ -f "$design_file" ]; then
  placeholder_files="$placeholder_files $design_file"
fi
if [ -f "$plan_file" ]; then
  placeholder_files="$placeholder_files $plan_file"
fi
if [ -f "docs/oss-survey.md" ]; then
  placeholder_files="$placeholder_files docs/oss-survey.md"
fi

placeholder_hits=""
for file in $placeholder_files; do
  if [ -f "$file" ]; then
    hits=$(grep -HnE 'TODO|TBD|FIXME|待确认|待补充|replace-me|【[^】]+】' "$file" 2>/dev/null || true)
    if [ -n "$hits" ]; then
      placeholder_hits="${placeholder_hits}${hits}
"
    fi
  fi
done
if [ -n "$placeholder_hits" ]; then
  fail "bare placeholders found; replace them with concrete facts or Q-xxx entries"
  printf '%s' "$placeholder_hits" | sed 's/^/      /'
else
  ok "no bare placeholders in checked facts"
fi

branch=$(git branch --show-current 2>/dev/null || true)
case "$branch" in
  "")
    fail "cannot determine current branch (detached HEAD or not a Git repository)"
    ;;
  main|master|develop)
    fail "protected branch '$branch' is not allowed for project work"
    ;;
  *)
    ok "working branch: $branch"
    ;;
esac

printf '\nNext conversation reading order:\n'
printf '  1. AGENTS.md\n'
printf '  2. %s\n' "$spec_file"
if [ "$need_design" -eq 1 ]; then
  printf '  3. %s\n' "$design_file"
else
  printf '  3. %s (if the task touches UI)\n' "$design_file"
fi
printf '  4. %s\n' "$decisions_file"
printf '  5. %s\n' "$plan_file"
printf '  6. %s\n' "$tasks_file"
printf '  7. %s\n' "$handoff_file"
printf '  8. git status --short\n'

printf '\n'
if [ "$errors" -gt 0 ]; then
  printf 'RESULT: FAIL (%s error(s))\n' "$errors"
  exit 1
fi

printf 'RESULT: PASS\n'
