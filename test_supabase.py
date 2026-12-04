
import os
import psycopg

from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

database_url = os.environ["SUPABASE_DATABASE_URL"]

try:

    with psycopg.connect(
        database_url,
        connect_timeout=10,
        row_factory=dict_row
    ) as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM public.proyectos
            """)

            resultado = cursor.fetchone()

            print("Conexion exitosa con Supabase")
            print("Total de proyectos:", resultado["total"])

            cursor.execute("""
                SELECT codigo, nombre, estado, progreso
                FROM public.proyectos
                WHERE codigo = %s
            """, ("PRY-001",))

            proyecto = cursor.fetchone()

            print("Proyecto encontrado:", proyecto)

except Exception as error:

    print("Error de conexion:", error)
