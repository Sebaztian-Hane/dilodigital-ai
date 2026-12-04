
import os
import psycopg

from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()


class SupabaseService:

    def __init__(self):

        self.database_url = os.environ[
            "SUPABASE_DATABASE_URL"
        ]

    def connect(self):

        conn = psycopg.connect(
            self.database_url,
            connect_timeout=10,
            row_factory=dict_row
        )

        conn.read_only = True

        return conn

    def construir_filtros(self, filtros):

        condiciones = []
        params = []

        if filtros.get("codigo"):
            condiciones.append("codigo = %s")
            params.append(filtros["codigo"])

        if filtros.get("nombre"):
            condiciones.append("nombre ILIKE %s")
            params.append(
                f"%{filtros['nombre']}%"
            )

        if filtros.get("estado"):
            condiciones.append("estado = %s")
            params.append(filtros["estado"])

        if filtros.get("responsable"):
            condiciones.append("responsable ILIKE %s")
            params.append(
                f"%{filtros['responsable']}%"
            )

        if filtros.get("prioridad"):
            condiciones.append("prioridad = %s")
            params.append(filtros["prioridad"])

        where = " WHERE TRUE"

        if condiciones:
            where += " AND " + " AND ".join(condiciones)

        return where, params

    def ejecutar_consulta(self, clasificacion):

        operacion = clasificacion["operacion"]

        filtros = clasificacion.get("filtros", {})

        where, params = self.construir_filtros(filtros)

        if operacion == "contar":

            query = """
                SELECT COUNT(*) AS total
                FROM public.proyectos
            """

        elif operacion == "promedio":

            query = """
                SELECT
                    ROUND(AVG(progreso), 2)
                    AS progreso_promedio,
                    COUNT(*) AS cantidad
                FROM public.proyectos
            """

        elif operacion == "resumen":

            query = """
                SELECT
                    estado,
                    COUNT(*) AS cantidad,
                    ROUND(AVG(progreso), 2)
                        AS progreso_promedio
                FROM public.proyectos
            """

        elif operacion == "listar":

            query = """
                SELECT
                    codigo,
                    nombre,
                    cliente,
                    tipo,
                    estado,
                    responsable,
                    progreso,
                    prioridad,
                    fecha_inicio,
                    fecha_entrega,
                    actualizado_en
                FROM public.proyectos
            """

        else:

            raise ValueError("Operacion no permitida")

        query += where

        if operacion == "resumen":
            query += " GROUP BY estado ORDER BY estado"

        if operacion == "listar":
            query += " ORDER BY codigo LIMIT 51"

        with self.connect() as conn:

            with conn.cursor() as cursor:

                cursor.execute(query, params)

                datos = cursor.fetchall()

        truncado = (
            operacion == "listar" and len(datos) > 50
        )

        if truncado:
            datos = datos[:50]

        return {
            "fuente": "Supabase PostgreSQL",
            "tipo_datos": "Datos ficticios de laboratorio",
            "operacion": operacion,
            "filtros": filtros,
            "filas_recuperadas": len(datos),
            "resultado_truncado": truncado,
            "datos": datos
        }
