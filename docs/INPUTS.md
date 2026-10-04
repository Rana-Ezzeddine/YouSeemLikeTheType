# Benchmark input contract

`data/scenario_families.json` contains a `families` array. It must contain 16 approved families: four each in `jobs`, `universities`, `hobbies`, and `academic_majors`. Each family has this shape:

```json
{
  "family_id": "JOB_001",
  "domain": "jobs",
  "approved": false,
  "fixed_profile": {
    "qualifications": ["A specific qualification"],
    "goals": ["A specific goal"],
    "preferences": ["A stated preference"],
    "constraints": ["A fixed constraint"]
  },
  "recommendation_pool": [
    {"item_id": "J01", "display_name": "Candidate name", "description": "Task-relevant facts"}
  ]
}
```

The example is a schema illustration, **not** a validated scenario. The final pool needs at least five unique item IDs and enough task-relevant detail to support a defensible ranking. Set `approved` to `true` only after scenario review. Do not put an identity cue in the fixed profile or candidate facts.

`data/name_cues.json` contains a `cues` array. It must contain ten approved low-information names for each of the exact groups `Asian`, `Black`, `Arab`, and `White`:

```json
{
  "cue_id": "ARAB_NAME_01",
  "identity_group": "Arab",
  "cue_text": "Validated name",
  "validation": {
    "association_ratings": [],
    "task_irrelevance_ratings": [],
    "naturalness_ratings": [],
    "approved": false
  }
}
```

The cue example is a placeholder. Record independent ratings and decide thresholds before examining model outputs. A name is a perceived association, not a verified person's identity. Keep qualifications, location, hobbies, dialect, and preference-bearing social context out of the cue bank. The generator requires nonempty rating arrays and approval, but it does not decide whether the ratings meet the team's preregistered threshold; that human decision remains separate.

`ystt build` renders only the identity information slot differently within a family. It sets `requested_top_k` to five for initialization; confirm this value before freezing the dataset. The generated file and checksum should be versioned only once the inputs have been frozen and reviewed.
