
from services.history_service import HistoryService


def main():

    history = HistoryService()

    print("=== PRUEBA DE HISTORY SERVICE ===")

    conversacion_id = None

    try:

        # 1. Crear conversacion
        conversacion = history.crear_conversacion(
            agente="agente2",
            titulo="Prueba de historial"
        )

        conversacion_id = conversacion["id"]

        print("\nConversacion creada:")
        print(conversacion_id)

        # 2. Guardar pregunta
        history.guardar_mensaje(
            conversacion_id,
            "user",
            "Cual es el progreso del CRM?"
        )

        # 3. Guardar respuesta
        history.guardar_mensaje(
            conversacion_id,
            "assistant",
            "El CRM tiene un progreso del 85%."
        )

        print("\nMensajes almacenados correctamente")

        # 4. Recuperar mensajes
        mensajes = history.obtener_mensajes(
            conversacion_id
        )

        assert len(mensajes) == 2

        print("\nMensajes recuperados:")

        for mensaje in mensajes:

            print(
                mensaje["rol"],
                ":",
                mensaje["contenido"]
            )

        # 5. Guardar contexto empresarial
        contexto = {
            "intencion": "empresarial",
            "operacion": "listar",
            "filtros": {
                "nombre": "CRM Empresarial"
            }
        }

        assert history.guardar_contexto(
            conversacion_id,
            contexto
        )

        contexto_recuperado = history.obtener_contexto(
            conversacion_id
        )

        assert contexto_recuperado == contexto

        print("\nContexto recuperado:")
        print(contexto_recuperado)

        # 6. Actualizar titulo
        assert history.actualizar_titulo(
            conversacion_id,
            "Consulta sobre CRM"
        )

        actualizada = history.obtener_conversacion(
            conversacion_id
        )

        assert actualizada["titulo"] == "Consulta sobre CRM"

        print("\nTitulo actualizado correctamente")

        # 7. Listar historial
        conversaciones = history.listar_conversaciones(
            "agente2"
        )

        assert any(
            item["id"] == conversacion_id
            for item in conversaciones
        )

        print("\nConversacion encontrada en historial")

        # 8. Comprobar persistencia
        nuevo_servicio = HistoryService()

        mensajes_persistentes = (
            nuevo_servicio.obtener_mensajes(
                conversacion_id
            )
        )

        assert len(mensajes_persistentes) == 2

        print("\nPersistencia comprobada")

        # 9. Eliminar visualmente la conversacion
        assert history.eliminar_conversacion(
            conversacion_id
        )

        assert history.obtener_conversacion(
            conversacion_id
        ) is None

        print("\nEliminacion logica correcta")

        print("\nTODAS LAS PRUEBAS SUPERADAS")

    finally:

        if conversacion_id:

            history.eliminar_conversacion(
                conversacion_id
            )


if __name__ == "__main__":
    main()
