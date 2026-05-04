import os
import json
import logging
import requests
import base64
from openai import OpenAI

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Configuración
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
WHATSAPP_TOKEN = os.getenv('WHATSAPP_TOKEN')
PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID')
VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN")

client = OpenAI(api_key=OPENAI_API_KEY)


def lambda_handler(event, context):
    # 1. VERIFICACIÓN DE WEBHOOK (GET)
    method = event.get("requestContext", {}).get("http", {}).get("method")
    if method == "GET":
        params = event.get("queryStringParameters", {})
        if params.get("hub.verify_token") == VERIFY_TOKEN:
            return {"statusCode": 200, "body": params.get("hub.challenge")}
        return {"statusCode": 403, "body": "Error de token"}

    # 2. PROCESAR MENSAJE (POST)
    try:
        body_raw = event.get('body', '{}')
        if event.get("isBase64Encoded", False):
            body_raw = base64.b64decode(body_raw).decode('utf-8')

        data = json.loads(body_raw)
        logger.info(f"PAYLOAD RECIBIDO: {json.dumps(data)}")

        # Extracción segura de datos
        entry = data.get('entry', [{}])[0]
        changes = entry.get('changes', [{}])[0]
        value = changes.get('value', {})
        messages_list = value.get('messages', [])

        if not messages_list:
            return {"statusCode": 200, "body": "No message"}

        msg = messages_list[0]
        phone = msg.get('from')

        # si envian una imagen le asignamos la etiqueta "pago_comprobante"
        if 'image' in msg:
            text = "pago_comprobante"

        # si envian texto o botones, lo extraemos correctamente
        else:
            text = msg.get('text', {}).get(
                'body') if 'text' in msg else msg.get('button', {}).get('text')

        if not text or not phone:
            return {"statusCode": 200, "body": "No text detected"}

        lowered = text.strip().lower()

        # --- RESPUESTA INMEDIATA AL COMPROBANTE ---
        if text == "pago_comprobante":
            send_whatsapp(
                phone, "✅ ¡Recibido! Estamos validando su transferencia. En unos minutos le confirmaremos el despacho.")
            return {"statusCode": 200, "body": "OK"}

        # 3. LÓGICA DE RESPUESTA FIJA (MENÚ Y NÚMEROS)
        opciones = {
            "1": "¡Excelente elección! Una Arepa con carne ($10) viene en camino. 🫓 ¿Deseas pedir algo más del menú o prefieres que te tome los datos de entrega?",
            "2": "¡Perfecto! Una Empanada ($5) ha sido anotada. 🥟 ¿Te gustaría añadir una bebida o algo más?",
            "3": "¡Vamos por eso! Una Papa rellena con huevo y pollo ($15) está en proceso. 🥔 ¿deseas añadir una bebida o algo más?",
            "4": "¡Genial! Un Jugo natural ($3) solicitado. 🥤 ¿Quieres acompañarlo con algunas de nuestras arepas?"
        }

        # Si el usuario mandó un número
        if lowered in opciones:
            send_whatsapp(phone, opciones[lowered])
            return {"statusCode": 200, "body": "OK"}

        # Si el usuario pidió el menú
        elif 'menu' in lowered or 'menú' in lowered:
            menu_txt = "Menú del día:\n1) Arepa con carne - $10\n2) Empanada - $5\n3) Papa rellena con huevo y pollo - $15\n4) Jugo natural - $3\n\nResponde con el número (1, 2, 3 o 4)."
            send_whatsapp(phone, menu_txt)
            return {"statusCode": 200, "body": "OK"}

        # Saludos
        elif any(s in lowered for s in ["hola", "buenas", "buenos días", "buen día", "buenas tardes", "Buenas noches"]):
            send_whatsapp(
                phone, "¡Hola! 👋 es un gusto atenderte, por favor escribe 'menu' para ver nuestras opciones.")
            return {"statusCode": 200, "body": "OK"}

        # NUEVA LÓGICA: Confirmación de finalización de orden y tipo de pago
        elif any(s in lowered for s in ["eso es todo", "no mas nada", "nada mas", "listo"]):
            final_msg = "¿Cual preferencia de pago deseas Utilizar?\n1) Efectivo\n2) Tarjeta\n3) Transferencia Nequi, Daviplata, Bancolombia)"
            send_whatsapp(phone, final_msg)
            return {"statusCode": 200, "body": "OK"}

        # NUEVAS REGLAS FIJAS
        # Horario de atención
        elif any(s in lowered for s in ["horario", "abierto", "cerrado", "atencion", "atención"]):
            send_whatsapp(
                phone, "Nuestro horario de atención es de lunes a domingo de 8:00 am a 10:00 pm. ¿En qué más puedo ayudarte?")
            return {"statusCode": 200, "body": "OK"}

        # Ubicación
        elif any(s in lowered for s in ["ubicacion", "ubicación", "direccion", "dirección", "donde estan ubicados", "donde están ubicados"]):
            send_whatsapp(
                phone, "Estamos ubicados en la Calle 123,Av. Principal . ¿En qué más puedo ayudarte?")
            return {"statusCode": 200, "body": "OK"}

        # Formas de pago
        elif any(s in lowered for s in ["métodos de pago", "tarjeta", "reciben transferencia"]):
            send_whatsapp(
                phone, "Aceptamos efectivo, tarjeta de débito/crédito y transferencias de Bancolombia Nequi y Daviplata. ¿En qué más puedo ayudarte?")
            return {"statusCode": 200, "body": "OK"}

        # Respuesta si escribe "Transferencia por "Nequi daviplata o bancolombia"
        elif any(s in lowered for s in ["nequi", "daviplata", "bancolombia", "enviado"]):
            msg_trans = "¡Excelente!  Por favor envíe el comprobante por aquí mismo para procesar su orden de inmediato."
            send_whatsapp(phone, msg_trans)
            return {"statusCode": 200, "body": "OK"}

        # Respuesta si es "Efectivo"
        elif any(s in lowered for s in ["efectivo", "pagar al recibir"]):
            msg_efectivo = "¡Perfecto! Su pedido será entregado en unos minutos. El pago se realizará al recibir. ¡Gracias por preferirnos!"
            send_whatsapp(phone, msg_efectivo)
            return {"statusCode": 200, "body": "OK"}

        # Agradecimiento
        elif any(s in lowered for s in ["gracias", "thank you", "ok gracias", "muchas gracias"]):
            send_whatsapp(
                phone, "De nada, ¡estamos aqui para servirte y gracias a ti por preferirnos!")
            return {"statusCode": 200, "body": "OK"}

        # 4. SI NO ES NADA DE LO ANTERIOR -> USAR IA
        ai_resp = ask_openai(text)
        send_whatsapp(phone, ai_resp)
        return {"statusCode": 200, "body": "OK"}

    except Exception as e:
        logger.error(f"ERROR CRÍTICO: {str(e)}")
        return {"statusCode": 200, "body": "Error"}


def send_whatsapp(phone, text):
    url = f"https://graph.facebook.com/v17.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}",
               "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "text",
        "text": {"body": text}
    }
    r = requests.post(url, headers=headers, json=payload, timeout=10)
    logger.info(f"META RESPONSE: {r.text}")


def ask_openai(user_text):
    try:
        instrucciones = (
            "Eres un mesero amable de un restaurante. "
            "MENÚ: Arepa con carne ($10), Papa rellena con huevo y pollo ($15), Empanada ($5), Jugo ($3)."
            "PAGOS: Aceptamos Transferencia (Bancolombia, Nequi y Daviplata) y Efectivo."
            "REGLA DE ORO: Si el cliente envía un comprobante o dice que ya pagó por Bancolombia, Nequi o Daviplata."
            "dile que estamos validando y su orden estará lista en unos minutos. "
            "UBICACIÓN: Estamos en [la Calle 123,Av. Principal]. "
            "HORARIO: Lunes-Domingo 8:00 am a 9:00 pm."
        )

        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": instrucciones},
                {"role": "user", "content": user_text}
            ]
        )
        return resp.choices.message.content
    except Exception as e:
        logger.error(f"Error OpenAI: {e}")
        return "Lo siento, por ahora solo puedo ayudarte con el 'menu'. Escribe 'menu' para ver opciones."
