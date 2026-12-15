def register_user(client, email, password):
    """Create a new Supabase account."""
    return client.auth.sign_up({
        "email": email,
        "password": password
    })


def login_user(client, email, password):
    """Login an existing user."""
    return client.auth.sign_in_with_password({
        "email": email,
        "password": password
    })


def logout_user(client):
    """Logout the current user."""
    return client.auth.sign_out()
