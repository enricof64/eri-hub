"""Tags and batch for each ECC skill, from its folder name (rules in order; first domain match wins).
Used by import_ecc.py. Tags are lowercase; `code` makes ERI offer the skill in ERI Code."""
import re

# (regex on folder name, domain tag, language/framework tags, batch)
RULES = [
    (r"^(mcp-server-patterns|opensource-pipeline|repo-scan)$", "engineering", [], "dev"),
    (r"^(ml-adoption|mle-workflow|recsys|pytorch)", "data", ["ml"], "dev"),
    (r"^prediction-market-oracle", "research", [], "domains"),
    (r"^(android|compose-multiplatform|kotlin)", "mobile", ["kotlin", "android"], "dev"),
    (r"^(swift|swiftui|ios-|liquid-glass|foundation-models)", "mobile", ["swift", "ios"], "dev"),
    (r"^(dart-|flutter)", "mobile", ["dart", "flutter"], "dev"),
    (r"^react-native", "mobile", ["react-native"], "dev"),
    (r"^(react|nextjs|vite|frontend-patterns|frontend-a11y|accessibility|click-path)", "web", ["react", "javascript"], "dev"),
    (r"^(angular)", "web", ["angular", "typescript"], "dev"),
    (r"^(vue|nuxt|ui-to-vue)", "web", ["vue", "javascript"], "dev"),
    (r"^(nestjs|nodejs|bun-|typescript)", "backend", ["typescript", "nodejs"], "dev"),
    (r"^(django|fastapi|python|pytorch)", "backend", ["python"], "dev"),
    (r"^(golang|go-)", "backend", ["go"], "dev"),
    (r"^(rust)", "backend", ["rust"], "dev"),
    (r"^(cpp)", "backend", ["cpp"], "dev"),
    (r"^(csharp|dotnet|fsharp)", "backend", ["dotnet"], "dev"),
    (r"^(java|jpa|mybatis|quarkus|springboot|kotlin-ktor|kotlin-exposed)", "backend", ["java"], "dev"),
    (r"^(laravel)", "backend", ["php"], "dev"),
    (r"^(perl)", "backend", ["perl"], "dev"),
    (r"^(rails)", "backend", ["ruby"], "dev"),
    (r"^(godot|gdscript)", "games", ["godot"], "dev"),
    (r"^(postgres|mysql|redis|clickhouse|database-migrations|prisma)", "data", ["database"], "dev"),
    (r"^(docker|kubernetes|terraform|deployment|flox|canary|uncloud)", "devops", [], "dev"),
    (r"^(backend-patterns|api-design|api-connector|hexagonal|architecture-decision|module-|contract-first|coding-standards|"
     r"error-handling|content-hash-cache|regex-vs-llm|inherit-legacy|brownfield|codebase-onboarding|code-tour|"
     r"change-impact|blueprint|design-system|tinystruct|generating-python|nodejs-keccak|windows-desktop|terminal-)", "engineering", [], "dev"),
    (r"(tdd|testing|e2e|test-|verification|ai-regression|browser-qa|eval-harness|benchmark|production-audit|quality-gate|plankton|codehealth)", "testing", [], "quality"),
    (r"(security|owasp|safety-guard|gateguard|hookify|mcp-dependency|defi-|llm-trading|hipaa|agent-payment|roundhouse|evm-|prediction-market-risk)", "security", [], "quality"),
    (r"^(agent-|agentic|autonomous|continuous-|council|dmux|loop-|orch-|plan-|team-|ralphinho|santa|dynamic-workflow|devfleet|nanoclaw|"
     r"operator-approval|parallel-execution|enterprise-agent|openclaw|hermes|deepseek-harness|skill-|rules-distill|config-|delivery-gate|"
     r"unified-memory|context-|iterative-retrieval|strategic-compact|token-|prompt-|cost-|latency|workspace-surface|"
     r"recursive-decision|ai-first|intent-driven|search-first|ecc-|configure-ecc|growth-log|story-lifecycle|living-docs|docs-governance|"
     r"automation-audit|project-flow|git-workflow|github-ops|jira|conventional|issue-review|loop-design|platform-factory|nasiko|"
     r"gan-style|leanrea|knowledge-ops|ito-|dev-team|plankton|ck$|terminal-ops)", "agents", [], "agents"),
    (r"^(healthcare)", "healthcare", [], "domains"),
    (r"^(carrier|customs|inventory|logistics|returns|production-scheduling|quality-nonconformance|energy-procurement|"
     r"counterparty|master-agreement|esign|visa-doc)", "logistics", [], "domains"),
    (r"^(cisco|netmiko|network-|homelab-)", "network", [], "domains"),
    (r"^(article-writing|brand-|content-engine|crosspost|seo|social-|marketing|short-video|lead-|investor-|x-api|connections-optimizer|"
     r"competit|customer-voice|product-|market-research|email-ops|messages-ops|mailtrap|unified-notifications|google-workspace|"
     r"customer-billing|finance-|ads|copy)", "marketing", [], "domains"),
    (r"^(deep-research|exa-search|scientific|data-scraper|osint|research-ops|documentation-lookup|nutrient|bengali|yoruba|"
     r"social-graph|dashboard-builder|data-throughput)", "research", [], "domains"),
    (r"^(frontend-|motion-|ui-|make-interfaces|taste|remotion|manim|blender|video|fal-ai|tasteforge|frontend-slides|plan-canvas|"
     r"i18n)", "design", [], "domains"),
]


def classify(name: str):
    for rx, domain, langs, batch in RULES:
        if re.search(rx, name):
            return domain, langs, batch
    return "general", [], "domains"


CODE_DESIGN = re.compile(r"^(frontend-|ui-to-vue|motion-|make-interfaces|liquid-glass)")


def tags_for(name: str):
    """(tags, batch) for a skill folder name."""
    domain, langs, batch = classify(name)
    tags = ["collection:ecc", domain, *langs]
    if "healthcare" in name or name == "hipaa-compliance":
        tags.append("healthcare")
    if batch in ("dev", "quality", "agents") or (batch == "domains" and CODE_DESIGN.search(name)):
        tags.append("code")
    out = []
    for t in tags:
        if t not in out:
            out.append(t)
    return out[:10], batch
