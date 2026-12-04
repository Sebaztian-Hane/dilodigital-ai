
import uuid

from flask import (
    Flask,
    jsonify,
    request,
    send_from_directory
)

from services.foundry_service import FoundryService

app = Flask(__name__)

foundry = FoundryService()
history = foundry.history


# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def uuid_valido(value):

    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return None


# ==========================================
# FRONTEND
# ==========================================

@app.get("/")
def index():

    return send_from_directory(
        "static",
        "index.html"
    )


# ==========================================
# AGENTES
# ==========================================

@app.get("/api/agents")
def agents():

    return jsonify({
        "agents": [
            {
                "id": "agente1",
                "name": "PixelArt Assistant",
                "description": "Diseño gráfico"
            },
            {
                "id": "agente2",
                "name": "Dev Assistant",
                "description": "Desarrollo de software"
            }
        ]
    })


# ==========================================
# CHAT
# ==========================================

@app.post("/api/chat")
def chat():

    data = request.get_json(silent=True) or {}

    agent = data.get("agent")
    message = data.get("message")
    conversation_id = data.get("conversation_id")

    if agent not in foundry.agents:

        return jsonify({
            "error": "Agente no valido"
        }), 400

    if not isinstance(message, str) or not message.strip():

        return jsonify({
            "error": "El mensaje es obligatorio"
        }), 400

    if len(message) > 12000:

        return jsonify({
            "error": "El mensaje es demasiado largo"
        }), 400

    if conversation_id:

        conversation_id = uuid_valido(conversation_id)

        if not conversation_id:

            return jsonify({
                "error": "Identificador no valido"
            }), 400

    try:

        result = foundry.chat(
            agent_key=agent,
            message=message,
            conversation_id=conversation_id
        )

        return jsonify(result)

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception(
            "Error al consultar Microsoft Foundry"
        )

        return jsonify({
            "error": "No se pudo completar la consulta"
        }), 502


# ==========================================
# LISTAR CONVERSACIONES
# ==========================================

@app.get("/api/conversations")
def conversations():

    agent = request.args.get("agent")

    if agent and agent not in foundry.agents:

        return jsonify({
            "error": "Agente no valido"
        }), 400

    try:

        items = history.listar_conversaciones(agent)

        return jsonify({
            "conversations": items
        })

    except Exception:

        app.logger.exception("Error recuperando historial")

        return jsonify({
            "error": "No se pudo recuperar el historial"
        }), 500


# ==========================================
# CREAR NUEVA CONVERSACION
# ==========================================

@app.post("/api/conversations/new")
def new_conversation():

    data = request.get_json(silent=True) or {}

    agent = data.get("agent")

    if agent not in foundry.agents:

        return jsonify({
            "error": "Agente no valido"
        }), 400

    try:

        result = foundry.nueva_conversacion(agent)

        return jsonify(result), 201

    except Exception:

        app.logger.exception("Error creando conversacion")

        return jsonify({
            "error": "No se pudo crear la conversacion"
        }), 500


# ==========================================
# RECUPERAR MENSAJES
# ==========================================

@app.get("/api/conversations/<uuid:conversation_id>/messages")
def conversation_messages(conversation_id):

    try:

        conversacion = history.obtener_conversacion(
            conversation_id
        )

        if not conversacion:

            return jsonify({
                "error": "Conversacion no encontrada"
            }), 404

        mensajes = history.obtener_mensajes(
            conversation_id
        )

        return jsonify({
            "conversation_id": str(conversation_id),
            "agent": conversacion["agente"],
            "titulo": conversacion["titulo"],
            "messages": mensajes
        })

    except Exception:

        app.logger.exception("Error recuperando mensajes")

        return jsonify({
            "error": "No se pudieron recuperar los mensajes"
        }), 500


# ==========================================
# RENOMBRAR CONVERSACION
# ==========================================

@app.patch("/api/conversations/<uuid:conversation_id>")
def rename_conversation(conversation_id):

    data = request.get_json(silent=True) or {}

    titulo = data.get("titulo")

    if not isinstance(titulo, str) or not titulo.strip():

        return jsonify({
            "error": "Titulo obligatorio"
        }), 400

    try:

        actualizado = history.actualizar_titulo(
            conversation_id,
            titulo
        )

        if not actualizado:

            return jsonify({
                "error": "Conversacion no encontrada"
            }), 404

        return jsonify({
            "success": True,
            "titulo": titulo.strip()[:100]
        })

    except Exception:

        app.logger.exception("Error actualizando titulo")

        return jsonify({
            "error": "No se pudo actualizar el titulo"
        }), 500


# ==========================================
# ELIMINACION LOGICA
# ==========================================

@app.delete("/api/conversations/<uuid:conversation_id>")
def delete_conversation(conversation_id):

    try:

        eliminado = history.eliminar_conversacion(
            conversation_id
        )

        if not eliminado:

            return jsonify({
                "error": "Conversacion no encontrada"
            }), 404

        return jsonify({
            "success": True
        })

    except Exception:

        app.logger.exception("Error eliminando conversacion")

        return jsonify({
            "error": "No se pudo eliminar la conversacion"
        }), 500


# ==========================================
# ESTADO DEL BACKEND
# ==========================================

@app.get("/api/health")
def health():

    return jsonify({
        "status": "ok",
        "service": "DiloDigital AI"
    })


# ==========================================
# INICIAR SERVIDOR
# ==========================================

if __name__ == "__main__":

    try:

        app.run(
            host="127.0.0.1",
            port=5000,
            debug=True,
            use_reloader=False
        )

    finally:

        foundry.close()
