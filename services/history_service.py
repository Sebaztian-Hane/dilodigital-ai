
import os
import uuid

import psycopg

from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

load_dotenv()


class HistoryService:

    def __init__(self):

        self.database_url = os.environ["HISTORY_DATABASE_URL"]

        self.usuario_id = uuid.UUID(
            os.environ["DEMO_USER_ID"]
        )

        self.agentes_validos = {
            "agente1",
            "agente2"
        }

    def connect(self):

        return psycopg.connect(
            self.database_url,
            connect_timeout=10,
            row_factory=dict_row
        )

    # ==========================================
    # 1. CREAR CONVERSACION
    # ==========================================

    def crear_conversacion(
        self,
        agente,
        titulo="Nueva conversacion"
    ):

        if agente not in self.agentes_validos:
            raise ValueError("Agente no valido")

        conversacion_id = uuid.uuid4()

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO public.conversaciones (
                        id,
                        usuario_id,
                        agente,
                        titulo,
                        activa
                    )
                    VALUES (%s, %s, %s, %s, TRUE)
                    RETURNING *
                """, (
                    conversacion_id,
                    self.usuario_id,
                    agente,
                    titulo[:100]
                ))

                return cursor.fetchone()

    # ==========================================
    # 2. OBTENER CONVERSACIONES
    # ==========================================

    def listar_conversaciones(self, agente=None):

        if agente and agente not in self.agentes_validos:
            raise ValueError("Agente no valido")

        query = """
            SELECT
                id,
                agente,
                titulo,
                creado_en,
                actualizado_en
            FROM public.conversaciones
            WHERE usuario_id = %s
            AND eliminada = FALSE
        """

        params = [self.usuario_id]

        if agente:

            query += " AND agente = %s"
            params.append(agente)

        query += """
            ORDER BY actualizado_en DESC
            LIMIT 100
        """

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute(query, params)

                return cursor.fetchall()

    # ==========================================
    # 3. OBTENER CONVERSACION POR ID
    # ==========================================

    def obtener_conversacion(self, conversacion_id):

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT *
                    FROM public.conversaciones
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                """, (
                    conversacion_id,
                    self.usuario_id
                ))

                return cursor.fetchone()

    # ==========================================
    # 4. VINCULAR CONVERSACION DE FOUNDRY
    # ==========================================

    def vincular_foundry(
        self,
        conversacion_id,
        foundry_conversation_id
    ):

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    UPDATE public.conversaciones
                    SET foundry_conversation_id = %s,
                        actualizado_en = NOW()
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                    AND (
                        foundry_conversation_id IS NULL
                        OR foundry_conversation_id = %s
                    )
                    RETURNING id
                """, (
                    foundry_conversation_id,
                    conversacion_id,
                    self.usuario_id,
                    foundry_conversation_id
                ))

                return cursor.fetchone() is not None

    # ==========================================
    # 5. GUARDAR MENSAJES
    # ==========================================

    def guardar_mensaje(
        self,
        conversacion_id,
        rol,
        contenido
    ):

        if rol not in ("user", "assistant"):
            raise ValueError("Rol de mensaje no valido")

        if not contenido or not contenido.strip():
            raise ValueError("Mensaje vacio")

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO public.mensajes (
                        conversacion_id,
                        rol,
                        contenido
                    )
                    SELECT id, %s, %s
                    FROM public.conversaciones
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                    RETURNING id
                """, (
                    rol,
                    contenido,
                    conversacion_id,
                    self.usuario_id
                ))

                mensaje = cursor.fetchone()

                if not mensaje:
                    raise ValueError(
                        "Conversacion no encontrada"
                    )

                cursor.execute("""
                    UPDATE public.conversaciones
                    SET actualizado_en = NOW()
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                """, (
                    conversacion_id,
                    self.usuario_id
                ))

                return mensaje["id"]

    # ==========================================
    # 6. RECUPERAR MENSAJES
    # ==========================================

    def obtener_mensajes(self, conversacion_id):

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        m.id,
                        m.rol,
                        m.contenido,
                        m.creado_en
                    FROM public.mensajes m
                    INNER JOIN public.conversaciones c
                        ON c.id = m.conversacion_id
                    WHERE c.id = %s
                    AND c.usuario_id = %s
                    AND c.eliminada = FALSE
                    ORDER BY m.id ASC
                """, (
                    conversacion_id,
                    self.usuario_id
                ))

                return cursor.fetchall()

    # ==========================================
    # 7. ACTUALIZAR TITULO
    # ==========================================

    def actualizar_titulo(
        self,
        conversacion_id,
        titulo
    ):

        titulo = titulo.strip()[:100]

        if not titulo:
            raise ValueError("Titulo vacio")

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    UPDATE public.conversaciones
                    SET titulo = %s,
                        actualizado_en = NOW()
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                    RETURNING id
                """, (
                    titulo,
                    conversacion_id,
                    self.usuario_id
                ))

                return cursor.fetchone() is not None

    # ==========================================
    # 8. GENERAR TITULO AUTOMATICO
    # ==========================================

    @staticmethod
    def generar_titulo(message):

        titulo = " ".join(message.split())

        if len(titulo) > 60:

            titulo = titulo[:57] + "..."

        return titulo or "Nueva conversacion"

    # ==========================================
    # 9. GUARDAR CONTEXTO DEL CLASIFICADOR
    # ==========================================

    def guardar_contexto(
        self,
        conversacion_id,
        contexto
    ):

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    UPDATE public.conversaciones
                    SET contexto_consulta = %s,
                        actualizado_en = NOW()
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                    RETURNING id
                """, (
                    Jsonb(contexto or {}),
                    conversacion_id,
                    self.usuario_id
                ))

                return cursor.fetchone() is not None

    # ==========================================
    # 10. RECUPERAR CONTEXTO DEL CLASIFICADOR
    # ==========================================

    def obtener_contexto(self, conversacion_id):

        conversacion = self.obtener_conversacion(
            conversacion_id
        )

        if not conversacion:
            return None

        return conversacion.get(
            "contexto_consulta"
        ) or {}

    # ==========================================
    # 11. ELIMINACION LOGICA
    # ==========================================

    def eliminar_conversacion(
        self,
        conversacion_id
    ):

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute("""
                    UPDATE public.conversaciones
                    SET eliminada = TRUE,
                        activa = FALSE,
                        actualizado_en = NOW()
                    WHERE id = %s
                    AND usuario_id = %s
                    AND eliminada = FALSE
                    RETURNING id
                """, (
                    conversacion_id,
                    self.usuario_id
                ))

                return cursor.fetchone() is not None
