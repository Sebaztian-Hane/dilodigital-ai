import re
import unicodedata


class QueryClassifier:
    ESTADOS = {
        'en desarrollo': 'en_desarrollo', 'en pruebas': 'en_pruebas',
        'completados': 'completado', 'completado': 'completado',
        'terminados': 'completado', 'finalizados': 'completado',
        'pendientes': 'pendiente', 'pendiente': 'pendiente',
        'suspendidos': 'suspendido', 'suspendido': 'suspendido',
    }
    PROYECTOS = {
        'crm': 'CRM Empresarial', 'ecommerce': 'Ecommerce Retail',
        'sistema pos': 'Sistema POS', 'chatbot de atencion': 'Chatbot de Atencion',
        'api de inventario': 'API de Inventario', 'portal educativo': 'Portal Educativo',
        'dashboard de ventas': 'Dashboard de Ventas', 'app de reservas': 'App de Reservas',
        'erp': 'ERP Administrativo', 'landing page': 'Landing Page Corporativa',
        'sistema de tickets': 'Sistema de Tickets', 'asistente documental': 'Asistente Documental RAG',
        'api de autenticacion': 'API de Autenticacion', 'plataforma de delivery': 'Plataforma de Delivery',
        'recursos humanos': 'Sistema de Recursos Humanos', 'automatizacion comercial': 'Automatizacion Comercial',
        'migracion de backend': 'Migracion de Backend', 'portal de facturacion': 'Portal de Facturacion',
        'api de notificaciones': 'API de Notificaciones',
        'plataforma de gestion de proyectos': 'Plataforma de Gestion de Proyectos',
    }
    RESPONSABLES = {
        'carlos mendoza': 'Carlos Mendoza', 'lucia torres': 'Lucia Torres',
        'diego ramirez': 'Diego Ramirez', 'ana flores': 'Ana Flores',
    }

    @staticmethod
    def normalizar(texto):
        texto = unicodedata.normalize('NFD', texto)
        texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
        return re.sub(r'^[^\w]+', '', texto.lower().strip()).strip()

    @staticmethod
    def resultado(intencion='general', operacion=None, filtros=None):
        return {'intencion': intencion, 'operacion': operacion, 'filtros': filtros or {}}

    def clasificar(self, message, contexto_anterior=None):
        texto = self.normalizar(message)
        filtros = {}
        patrones_tecnicos = [
            r'\bcomo (crear|programar|implementar|configurar|desarrollar)\b',
            r'\bque es\b', r'\bcomo funciona\b', r'\bejemplo de codigo\b',
        ]
        if any(re.search(p, texto) for p in patrones_tecnicos):
            return self.resultado()

        codigos = set(re.findall(r'\bpry-\d+\b', texto))
        nombres = {nombre for alias, nombre in self.PROYECTOS.items()
                   if re.search(rf'\b{re.escape(alias)}\b', texto)}
        if len(codigos) > 1 or len(nombres) > 1:
            return self.resultado('aclaracion')
        if codigos:
            filtros['codigo'] = next(iter(codigos)).upper()
        elif nombres:
            filtros['nombre'] = next(iter(nombres))

        estados = {estado for palabra, estado in self.ESTADOS.items()
                   if re.search(rf'\b{re.escape(palabra)}\b', texto)}
        responsables = {nombre for alias, nombre in self.RESPONSABLES.items()
                        if re.search(rf'\b{re.escape(alias)}\b', texto)}
        prioridades = set(re.findall(r'\bprioridad\s+(alta|media|baja)\b', texto))
        if any(len(v) > 1 for v in (estados, responsables, prioridades)):
            return self.resultado('aclaracion')
        for clave, valores in [('estado', estados), ('responsable', responsables), ('prioridad', prioridades)]:
            if valores:
                filtros[clave] = next(iter(valores))

        # Seguimientos singulares: no heredar filtros de un conteo global.
        seguimiento = re.search(
            r'^(?:y\s+)?(?:quien (?:es|lo|la)|cual es su|cuando se entrega|'
            r'cuanto ha avanzado|que progreso tiene|que estado tiene|'
            r'su responsable|su progreso|su estado)\b', texto)
        if seguimiento and not (filtros.get('codigo') or filtros.get('nombre')):
            anteriores = (contexto_anterior or {}).get('filtros', {})
            identidad = {k: anteriores[k] for k in ('codigo', 'nombre') if anteriores.get(k)}
            if not identidad:
                return self.resultado('aclaracion')
            filtros = {**identidad, **filtros}

        empresarial = bool(filtros) or bool(re.search(
            r'\b(?:proyectos?|progreso|avance|responsables?|asignados?|'
            r'fecha de entrega|prioridad|clientes?|estado actual|empresarial)\b', texto))
        if not empresarial:
            return self.resultado()

        # Una referencia singular sin identidad no requiere un listado global.
        if not filtros and re.search(r'\b(?:su|del|este|ese)\s+(?:proyecto|responsable|progreso|avance|estado)\b', texto):
            return self.resultado('aclaracion')

        if re.search(r'\b(?:por cada estado|por estado|resumen general)\b', texto):
            operacion = 'resumen'
        elif 'promedio' in texto:
            operacion = 'promedio'
        elif re.search(r'\b(cuantos|cuantas|cantidad|conteo|total)\b', texto):
            operacion = 'contar'
        else:
            operacion = 'listar'
        return self.resultado('empresarial', operacion, filtros)
