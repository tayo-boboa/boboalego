# Local project memory

Project memory is local-only. No GoHighLevel account or cloud upload is needed.
A project record, its transcript, keyframes, captions, and optional video stay on
the laptop.

## Import a project

Create a JSON manifest next to the clip:

```json
{
  "title": "Our treehouse",
  "session": 4,
  "description": "We built a treehouse with a moving roof.",
  "video": "our-treehouse.mp4",
  "transcript": [
    {
      "start": 0,
      "end": 12,
      "text": "We made a roof that opens with a motor."
    }
  ],
  "keyframes": [
    {
      "time": 6,
      "caption": "A green roof over a small treehouse."
    }
  ],
  "captions": "We made a roof that opens with a motor."
}
```

Then import it:

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/import_project.py project.json --approve
```

Use `--approve` only after a coach has reviewed the clip. Without it, the
project stays `pending` and is not retrievable.

The video is copied to:

```text
data/media/projects/{project_id}/source.mp4
```

The database is:

```text
data/projects.sqlite3
```

Both are ignored by git.

## What is redacted

Before storage and indexing, project text is redacted for:

- URLs
- emails
- phone numbers
- postcodes
- name phrases
- location phrases
- the team's known member nicknames

Project chunks therefore never contain a child's name.

## Recall

Approved projects are searchable by Ask:

```text
What did we build last time?
What did we build in session 4?
Tell me about our treehouse.
```

The answer uses the project title, session, description, and a short transcript
or keyframe excerpt. Pending and rejected projects are not returned.

## Delete

Coach deletion removes:

- the SQLite project row
- all project chunks
- the local project media folder

There is no GHL asset to remove in local-only mode.
