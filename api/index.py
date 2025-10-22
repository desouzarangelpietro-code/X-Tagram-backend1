from flask import Flask, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import uuid
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db_json import read_json, write_json

app = Flask(__name__)

BASE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
USERS_FILE = os.path.join(BASE_PATH, "users.json")
POSTS_FILE = os.path.join(BASE_PATH, "posts.json")
COMMENTS_FILE = os.path.join(BASE_PATH, "comments.json")
MESSAGES_FILE = os.path.join(BASE_PATH, "messages.json")

# Garante que os arquivos existem (importante no serverless!)
def ensure_files():
    os.makedirs(BASE_PATH, exist_ok=True)
    for f in [USERS_FILE, POSTS_FILE, COMMENTS_FILE, MESSAGES_FILE]:
        if not os.path.exists(f):
            with open(f, "w") as file:
                file.write("[]")
ensure_files()

# ------------------ USERS ------------------

def get_user_by_username(username):
    users = read_json(USERS_FILE)
    for user in users:
        if user["username"] == username:
            return user
    return None

def get_user_by_id(user_id):
    users = read_json(USERS_FILE)
    for user in users:
        if user["id"] == user_id:
            return user
    return None

@app.route("/api/register", methods=["POST"])
def register():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        return jsonify({"error": "Usuário e senha obrigatórios!"}), 400

    users = read_json(USERS_FILE)
    if any(u["username"] == username for u in users):
        return jsonify({"error": "Usuário já existe!"}), 409

    user = {
        "id": str(uuid.uuid4()),
        "username": username,
        "password_hash": generate_password_hash(password),
        "bio": data.get("bio", ""),
        "avatar_url": data.get("avatar_url", ""),
        "followers": [],
        "following": []
    }
    users.append(user)
    write_json(USERS_FILE, users)
    return jsonify({"message": "Usuário cadastrado com sucesso!"}), 201

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    user = get_user_by_username(username)
    if user and check_password_hash(user["password_hash"], password):
        return jsonify({"message": "Login realizado!", "user_id": user["id"]})
    else:
        return jsonify({"error": "Usuário ou senha inválidos!"}), 401

@app.route("/api/user/<user_id>", methods=["GET"])
def get_user(user_id):
    user = get_user_by_id(user_id)
    if user:
        user_copy = user.copy()
        if "password_hash" in user_copy:
            del user_copy["password_hash"]
        return jsonify(user_copy)
    return jsonify({"error": "Usuário não encontrado!"}), 404

@app.route("/api/user/<user_id>", methods=["PUT"])
def update_user(user_id):
    users = read_json(USERS_FILE)
    for user in users:
        if user["id"] == user_id:
            data = request.json
            user["bio"] = data.get("bio", user["bio"])
            user["avatar_url"] = data.get("avatar_url", user["avatar_url"])
            write_json(USERS_FILE, users)
            return jsonify({"message": "Usuário atualizado!"})
    return jsonify({"error": "Usuário não encontrado!"}), 404

# ------------------ POSTS ------------------

@app.route("/api/posts", methods=["GET"])
def list_posts():
    posts = read_json(POSTS_FILE)
    user_id = request.args.get("user_id")
    if user_id:
        posts = [p for p in posts if p["user_id"] == user_id]
    posts = sorted(posts, key=lambda x: x.get("created_at", ""), reverse=True)
    return jsonify(posts)

@app.route("/api/posts", methods=["POST"])
def create_post():
    data = request.json
    user_id = data.get("user_id")
    content = data.get("content", "")
    image_url = data.get("image_url", "")
    if not user_id or not content:
        return jsonify({"error": "user_id e content obrigatórios"}), 400
    post = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "content": content,
        "image_url": image_url,
        "created_at": data.get("created_at", ""),
        "likes": [],
        "comments": []
    }
    posts = read_json(POSTS_FILE)
    posts.append(post)
    write_json(POSTS_FILE, posts)
    return jsonify({"message": "Post criado!", "post_id": post["id"]}), 201

@app.route("/api/posts/<post_id>", methods=["GET"])
def get_post(post_id):
    posts = read_json(POSTS_FILE)
    for post in posts:
        if post["id"] == post_id:
            return jsonify(post)
    return jsonify({"error": "Post não encontrado!"}), 404

@app.route("/api/posts/<post_id>", methods=["PUT"])
def update_post(post_id):
    posts = read_json(POSTS_FILE)
    for post in posts:
        if post["id"] == post_id:
            data = request.json
            post["content"] = data.get("content", post["content"])
            post["image_url"] = data.get("image_url", post["image_url"])
            write_json(POSTS_FILE, posts)
            return jsonify({"message": "Post atualizado!"})
    return jsonify({"error": "Post não encontrado!"}), 404

@app.route("/api/posts/<post_id>", methods=["DELETE"])
def delete_post(post_id):
    posts = read_json(POSTS_FILE)
    posts = [post for post in posts if post["id"] != post_id]
    write_json(POSTS_FILE, posts)
    return jsonify({"message": "Post deletado!"})

# ------------------ LIKES ------------------

@app.route("/api/posts/<post_id>/like", methods=["POST"])
def like_post(post_id):
    data = request.json
    user_id = data.get("user_id")
    posts = read_json(POSTS_FILE)
    for post in posts:
        if post["id"] == post_id:
            if user_id not in post["likes"]:
                post["likes"].append(user_id)
                write_json(POSTS_FILE, posts)
            return jsonify({"message": "Post curtido!"})
    return jsonify({"error": "Post não encontrado!"}), 404

@app.route("/api/posts/<post_id>/unlike", methods=["POST"])
def unlike_post(post_id):
    data = request.json
    user_id = data.get("user_id")
    posts = read_json(POSTS_FILE)
    for post in posts:
        if post["id"] == post_id:
            if user_id in post["likes"]:
                post["likes"].remove(user_id)
                write_json(POSTS_FILE, posts)
            return jsonify({"message": "Curtida removida!"})
    return jsonify({"error": "Post não encontrado!"}), 404

# ------------------ COMMENTS ------------------

@app.route("/api/posts/<post_id>/comments", methods=["GET"])
def list_comments(post_id):
    comments = read_json(COMMENTS_FILE)
    post_comments = [c for c in comments if c["post_id"] == post_id]
    return jsonify(post_comments)

@app.route("/api/posts/<post_id>/comments", methods=["POST"])
def add_comment(post_id):
    data = request.json
    user_id = data.get("user_id")
    content = data.get("content", "")
    if not user_id or not content:
        return jsonify({"error": "user_id e content obrigatórios"}), 400
    comment = {
        "id": str(uuid.uuid4()),
        "post_id": post_id,
        "user_id": user_id,
        "content": content,
        "created_at": data.get("created_at", "")
    }
    comments = read_json(COMMENTS_FILE)
    comments.append(comment)
    write_json(COMMENTS_FILE, comments)
    # Também adiciona referência no post
    posts = read_json(POSTS_FILE)
    for post in posts:
        if post["id"] == post_id:
            post["comments"].append(comment["id"])
            break
    write_json(POSTS_FILE, posts)
    return jsonify({"message": "Comentário adicionado!", "comment_id": comment["id"]}), 201

# ------------------ FEED ------------------

@app.route("/api/feed", methods=["GET"])
def feed():
    posts = read_json(POSTS_FILE)
    posts = sorted(posts, key=lambda x: x.get("created_at", ""), reverse=True)
    return jsonify(posts)

# ------------------ MESSAGES ------------------

@app.route("/api/messages", methods=["POST"])
def send_message():
    data = request.json
    sender_id = data.get("sender_id")
    receiver_id = data.get("receiver_id")
    content = data.get("content", "")
    if not sender_id or not receiver_id or not content:
        return jsonify({"error": "sender_id, receiver_id e content são obrigatórios"}), 400
    message = {
        "id": str(uuid.uuid4()),
        "sender_id": sender_id,
        "receiver_id": receiver_id,
        "content": content,
        "created_at": data.get("created_at", "")
    }
    messages = read_json(MESSAGES_FILE)
    messages.append(message)
    write_json(MESSAGES_FILE, messages)
    return jsonify({"message": "Mensagem enviada!", "message_id": message["id"]}), 201

@app.route("/api/messages", methods=["GET"])
def get_messages():
    user1 = request.args.get("user1")
    user2 = request.args.get("user2")
    messages = read_json(MESSAGES_FILE)
    filtered = [m for m in messages if
                (m["sender_id"] == user1 and m["receiver_id"] == user2) or
                (m["sender_id"] == user2 and m["receiver_id"] == user1)]
    filtered = sorted(filtered, key=lambda x: x.get("created_at", ""))
    return jsonify(filtered)

# ------------------ HANDLER FOR VERCEL ------------------

# Vercel espera a variável 'app'
handler = app