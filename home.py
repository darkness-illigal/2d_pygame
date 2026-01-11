from fastapi import FastAPI

app = FastAPI()

spusok = []

@app.post("/user/add")
def user_add(login: str, name: str, priswze: str, age: int):
    for i in spusok:
        if i['login'] == login:
            return {'mesege': "Користувач вже є"}

    new_user = {'login': login, 'name': name, 'priswze': priswze, 'age': age}
    spusok.append(new_user)
    return {'mesege': "Користувача створено", 'user': new_user}

@app.get("/user/get-all")
def get_users():
    return {"users": spusok}

@app.get("/user/{login}")
def get_user(login):
    for user in spusok:
        if user["login"] == login:
            return user

    return {"message": "No user found!"}

@app.delete("/user/delete/")
def delete_user(login):
    for user in spusok:
        if user["login"] == login:
            spusok.remove(user)
            return (f"{user} delete succesful")
        
    return {"message": "No user found!"}

@app.put("/user/edit/{login}")
def put_user(login, age, name):
    for user in spusok:
        if user["login"] == login:
            user['name'] = name
            user['age'] = age
            return (f"{user} {age} replace succesful")
    return {"message": "No user found!"}