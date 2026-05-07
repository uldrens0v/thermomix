import Alexa from 'ask-sdk-core';

const ENDPOINT_MATCH = 'https://underdone-snide-onstage.ngrok-free.dev/match-text';
const ENDPOINT_SAVE  = 'https://underdone-snide-onstage.ngrok-free.dev/match-and-save-text';

const lento = texto => `<speak><prosody rate="85%">${texto}</prosody></speak>`;

async function callBackend(url, consulta, timeoutMs = 8000) {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'ngrok-skip-browser-warning': 'true'
            },
            body: JSON.stringify({ text: consulta, limit: 3 }),
            signal: ctrl.signal
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } finally {
        clearTimeout(t);
    }
}

const LaunchRequestHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'LaunchRequest';
    },
    handle(handlerInput) {
        return handlerInput.responseBuilder
            .speak(lento('La skill está funcionando. ¿Qué ingredientes quieres buscar?'))
            .reprompt('¿Qué ingredientes quieres buscar?')
            .getResponse();
    }
};

const ConsultarIntentHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'IntentRequest'
            && Alexa.getIntentName(handlerInput.requestEnvelope) === 'ConsultarIntent';
    },
    async handle(handlerInput) {
        const consulta = Alexa.getSlotValue(handlerInput.requestEnvelope, 'consulta');
        if (!consulta || !consulta.trim()) {
            return handlerInput.responseBuilder
                .speak(lento('No he entendido los ingredientes. ¿Qué ingredientes quieres buscar?'))
                .reprompt('¿Qué ingredientes quieres buscar?')
                .getResponse();
        }
        try {
            const datos = await callBackend(ENDPOINT_MATCH, consulta);
            const matched = datos?.query?.matched ?? [];
            const notFound = datos?.query?.not_found ?? [];
            const results = datos?.results ?? [];

            if (matched.length === 0) {
                const txt = notFound.length > 0
                    ? `No he reconocido los ingredientes: ${notFound.join(', ')}.`
                    : 'No he reconocido ningún ingrediente.';
                return handlerInput.responseBuilder.speak(lento(txt)).getResponse();
            }
            if (results.length === 0) {
                return handlerInput.responseBuilder
                    .speak(lento(`He reconocido ${matched.join(', ')}, pero no he encontrado recetas.`))
                    .getResponse();
            }
            const top = results.slice(0, 3).map(r => r.name).join(', ');
            const aviso = notFound.length > 0 ? ` No he reconocido: ${notFound.join(', ')}.` : '';
            const texto = results.length === 1
                ? `He encontrado una receta con ${matched.join(', ')}: ${top}.${aviso}`
                : `He encontrado ${results.length} recetas con ${matched.join(', ')}. Las mejores son: ${top}.${aviso}`;
            return handlerInput.responseBuilder.speak(lento(texto)).getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(lento(`Error: ${error.name}. ${error.message}`))
                .getResponse();
        }
    }
};

const GuardarRecetaIntentHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'IntentRequest'
            && Alexa.getIntentName(handlerInput.requestEnvelope) === 'GuardarRecetaIntent';
    },
    async handle(handlerInput) {
        const consulta = Alexa.getSlotValue(handlerInput.requestEnvelope, 'consulta');
        if (!consulta || !consulta.trim()) {
            return handlerInput.responseBuilder
                .speak(lento('Dime con qué ingredientes quieres que guarde una receta.'))
                .reprompt('¿Qué ingredientes tienes?')
                .getResponse();
        }
        try {
            const datos = await callBackend(ENDPOINT_SAVE, consulta);
            const matched = datos?.query?.matched ?? [];
            const results = datos?.results ?? [];
            const saved = datos?.saved;
            const saveError = datos?.save_error;

            if (matched.length === 0 || results.length === 0) {
                return handlerInput.responseBuilder
                    .speak(lento('No he encontrado ninguna receta con esos ingredientes, así que no he guardado nada.'))
                    .getResponse();
            }
            if (saved) {
                return handlerInput.responseBuilder
                    .speak(lento(`He guardado la receta ${saved.recipe_name} en tu lista ${saved.collection_name}.`))
                    .getResponse();
            }
            return handlerInput.responseBuilder
                .speak(lento(`He encontrado recetas pero no he podido guardarlas. ${saveError ?? ''}`))
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(lento(`Error al guardar: ${error.name}. ${error.message}`))
                .getResponse();
        }
    }
};

const FallbackIntentHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'IntentRequest';
    },
    handle(handlerInput) {
        const intentName = Alexa.getIntentName(handlerInput.requestEnvelope);
        return handlerInput.responseBuilder
            .speak(`<speak><prosody rate="85%">No sé cómo manejar el intent ${intentName}.</prosody></speak>`)
            .getResponse();
    }
};

const SessionEndedRequestHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'SessionEndedRequest';
    },
    handle(handlerInput) {
        return handlerInput.responseBuilder.getResponse();
    }
};

const ErrorHandler = {
    canHandle() { return true; },
    handle(handlerInput, error) {
        console.error('Error:', error);
        return handlerInput.responseBuilder
            .speak(lento(`Error: ${error.name}. ${error.message}`))
            .getResponse();
    }
};

export const handler = Alexa.SkillBuilders.custom()
    .addRequestHandlers(
        LaunchRequestHandler,
        ConsultarIntentHandler,
        GuardarRecetaIntentHandler,
        FallbackIntentHandler,
        SessionEndedRequestHandler
    )
    .addErrorHandlers(ErrorHandler)
    .lambda();