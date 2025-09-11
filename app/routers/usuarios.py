# app/routers/usuarios.py
from fastapi import APIRouter, Depends, HTTPException
from ..models import UsuarioLogin, UsuarioCadastro
from ..auth import get_usuario, gerar_hash, autenticar_usuario, criar_token, get_usuario_atual
from ..database import usuarios
from ..config import ACCESS_TOKEN_EXPIRE_MINUTES
from datetime import timedelta
from ..viacep import buscar_cep
from flask_jwt_extended import get_jwt_identity
from flask import Flask
from flask_jwt_extended import jwt_required, get_jwt_identity

app = Flask(__name__)

router = APIRouter(prefix="/usuarios", tags=["Usuários"])

@app.route('/usuarios/<int:user_id>', methods=['DELETE'])
@jwt_required()
def deletar_usuario(user_id):
    usuario = Usuario.query.get_or_404(user_id)
    usuario_logado_id = get_jwt_identity()  # pega ID do usuário logado no token

    if usuario_logado_id == user_id:
        return jsonify({'erro': 'Usuário logado não pode deletar a si mesmo'}), 403

    db.session.delete(usuario)
    db.session.commit()
    return jsonify({'msg': 'Usuário deletado com sucesso'})
@app.route('/usuarios', methods=['GET'])
def listar_usuarios():
    usuarios = Usuario.query.all()
    resultado = []
    for u in usuarios:
        resultado.append({
            'id': u.id,
            'username': u.username,
            'email': u.email,
        })
    return jsonify(resultado)
@app.route('/usuarios/<int:user_id>', methods=['PUT'])
def atualizar_usuario(user_id):
    dados = request.json
    usuario = Usuario.query.get_or_404(user_id)
    
    # Não pode mudar username
    if 'username' in dados and dados['username'] != usuario.username:
        return jsonify({'erro': 'Não pode alterar o username'}), 400
    
    # Atualiza os campos permitidos
    if 'email' in dados:
        usuario.email = dados['email']
    if 'password' in dados:
        usuario.password = dados['password']  # Melhor hashear na prática
    
    db.session.commit()
    return jsonify({'msg': 'Usuário atualizado com sucesso'})


@router.get("/test")
def test():
    return {"mensagem": "OK, tudo certo!"}

@router.post("/registro")
def registrar(usuariox: UsuarioCadastro):
#def registrar(usuariox: UsuarioCadastro, usuario=Depends(get_usuario_atual)):
    userData = get_usuario(usuariox.username)
    if userData:
        raise HTTPException(status_code=400, detail='Usuário já existe')
    hash_senha = gerar_hash(usuariox.password)

    dadosCep = buscar_cep(usuariox.cep)
    # chamar o viacep
    # adicionar no insert_one os demais dados
    usuarios.insert_one({
        "username":usuariox.username, 
        "password": hash_senha,
        "cep": usuariox.cep,
        "numero": usuariox.numero,
        "complemento": usuariox.complemento,
        "logradouro": dadosCep["logradouro"],
        "bairro": dadosCep["bairro"],
        "localidade": dadosCep["localidade"],
        "uf": dadosCep["uf"],
        })

    return {"mensagem": "Usuário registrado com sucesso!"} 

@router.post("/login")
def logar(usuario: UsuarioLogin):
    autenticado = autenticar_usuario(usuario.username, usuario.password)

    if not autenticado:
        raise HTTPException(status_code=400, detail='Usuário ou Senha Inválidos')

    access_token = criar_token(
        data={"sub":autenticado["username"]},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    return {"token": access_token, "expires": timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)} 