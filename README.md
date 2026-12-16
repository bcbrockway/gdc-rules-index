# gdc-rules-index

English-only Markdown rules reference for Warhammer 40,000 11th edition, generated from
[game-datacards/datasources](https://github.com/game-datacards/datasources) (`11th/gdc`).
The source JSON repeats every field in 8 languages and embeds HTML; this strips both so an LLM can
read just the rules it needs (about 740 KB of Markdown instead of 25 MB of JSON).

- `INDEX.md` — start here: every rule, keyword, stratagem and FAQ file with links.
- `rules/core-rules/` — core rules, one file per section; rule numbers match the official references.
- `rules/faqs/` — FAQ and errata, one file per publication (these override the core text).
- `rules/keywords.md`, `rules/core-stratagems.md`, plus Chapter Approved, Event Companion, Combat Patrol and Legends.

Not included yet: unit datasheets, faction stratagems/detachments, missions.

## Regenerate
```
git clone --depth 1 https://github.com/game-datacards/datasources
python3 tools/build_index.py datasources/11th/gdc
```
Output is deterministic; commit the result. Rules text belongs to Games Workshop.

## Use with Claude.ai
Create a Project and add `INDEX.md` and `rules/` as project knowledge (upload or GitHub sync).
