from datetime import datetime, timezone


TABLE_NAME = "journal_entries"


def get_entries(client, user_id):
    """Get all journal entries of the logged-in user."""
    response = (
        client.table(TABLE_NAME)
        .select("*")
        .eq("user_id", user_id)
        .order("entry_date", desc=True)
        .order("created_at", desc=True)
        .execute()
    )

    return response.data or []


def add_entry(client, user_id, title, content, mood, entry_date):
    """Save a new journal entry."""

    data = {
        "user_id": user_id,
        "title": title,
        "content": content,
        "mood": mood,
        "entry_date": str(entry_date)
    }

    return (
        client.table(TABLE_NAME)
        .insert(data)
        .execute()
    )


def update_entry(
    client,
    user_id,
    entry_id,
    title,
    content,
    mood,
    entry_date
):
    """Update an existing journal entry."""

    data = {
        "title": title,
        "content": content,
        "mood": mood,
        "entry_date": str(entry_date),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    return (
        client.table(TABLE_NAME)
        .update(data)
        .eq("id", entry_id)
        .eq("user_id", user_id)
        .execute()
    )


def delete_entry(client, user_id, entry_id):
    """Delete an existing journal entry."""

    return (
        client.table(TABLE_NAME)
        .delete()
        .eq("id", entry_id)
        .eq("user_id", user_id)
        .execute()
    )
