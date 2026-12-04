import os
import uuid

import psycopg

from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()


def main():

    database_url = os.environ["HISTORY_DATABASE_URL"]
    usuario_id = os.environ["DEMO_USER_ID"]

    print("=== PRUEBA DEL SERVICIO DE HISTORIAL ===")

    with psycopg.connect(
        database_url,
        connect_timeout=10,
        row_factory=dict_row
    ) as conn:

        try:

            with conn.cursor() as cursor:

                # Verificar el usuario de PostgreSQL
                cursor.execute("""
                    SELECT current_user AS usuario
                """)

                print(
                    "\nUsuario PostgreSQL:",
                    cursor.fetchone()["usuario"]
                )

                # Verificar usuario de demostracion
                cursor.execute("""
                    SELECT id, nombre, email
                    FROM public.usuarios
                    WHERE id = %s
                """, (usuario_id,))

                usuario = cursor.fetchone()

                if not usuario:
                    raise ValueError(
                        "El usuario demo no existe"
                    )

                print("\nUsuario encontrado:", usuario)

                # Verificar permisos efectivos
                cursor.execute("""
                    SELECT
                        has_table_privilege(
                            current_user,
                            'public.proyectos',
                            'SELECT'
                        ) AS leer_proyectos,

                        has_table_privilege(
                            current_user,
                            'public.proyectos',
                            'UPDATE'
                        ) AS modificar_proyectos,

                        has_table_privilege(
                            current_user,
                            'public.conversaciones',
                            'INSERT'
                        ) AS crear_conversaciones,

                        has_table_privilege(
                            current_user,
                            'public.mensajes',
                            'INSERT'
                        ) AS guardar_mensajes
                """)

                permisos = cursor.fetchone()

                print("\nPermisos:", permisos)

                assert not permisos["leer_proyectos"]
                assert not permisos["modificar_proyectos"]
                assert permisos["crear_conversaciones"]
                assert permisos["guardar_mensajes"]

                # Crear conversacion temporal
                conversacion_id = uuid.uuid4()

                cursor.execute("""
                    INSERT INTO public.conversaciones (
                        id,
                        usuario_id,
                        agente,
                        titulo,
                        activa
                    )
                    VALUES (%s, %s, %s, %s, FALSE)
                """, (
                    conversacion_id,
                    usuario_id,
                    "agente2",
                    "Conversacion de prueba"
                ))

                print("\nConversacion creada correctamente")

                # Insertar mensaje temporal
                cursor.execute("""
                    INSERT INTO public.mensajes (
                        conversacion_id,
                        rol,
                        contenido
                    )
                    VALUES (%s, %s, %s)
                """, (
                    conversacion_id,
                    "user",
                    "Hola Dev Assistant"
                ))

                print("Mensaje almacenado correctamente")

                # Insertar respuesta temporal
                cursor.execute("""
                    INSERT INTO public.mensajes (
                        conversacion_id,
                        rol,
                        contenido
                    )
                    VALUES (%s, %s, %s)
                """, (
                    conversacion_id,
                    "assistant",
                    "Hola, como puedo ayudarte?"
                ))

                # Recuperar historial
                cursor.execute("""
                    SELECT rol, contenido
                    FROM public.mensajes
                    WHERE conversacion_id = %s
                    ORDER BY id
                """, (conversacion_id,))

                mensajes = cursor.fetchall()

                assert len(mensajes) == 2

                print("\nHistorial recuperado:")

                for mensaje in mensajes:

                    print(
                        mensaje["rol"],
                        ":",
                        mensaje["contenido"]
                    )

                print("\nTodas las pruebas superadas.")

        finally:

            # Evitar guardar los registros de prueba
            conn.rollback()

            print("Registros de prueba revertidos.")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print(
            "Error:",
            type(error).__name__,
            str(error)
        )

        raise SystemExit(1)
