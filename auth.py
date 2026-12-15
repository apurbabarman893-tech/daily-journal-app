def register_user(client, email, password):
    return client.auth.sign_up({
        "email": email.strip(),
        "password": password
    })


def login_user(client, email, password):
    return client.auth.sign_in_with_password({
        "email": email.strip(),
        "password": password
    })


def logout_user(client):
    return client.auth.sign_out()
