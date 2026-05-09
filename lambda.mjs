import Alexa from 'ask-sdk-core';

const BASE_URL = 'https://underdone-snide-onstage.ngrok-free.dev';
const ENDPOINT_MATCH       = `${BASE_URL}/match-text`;
const ENDPOINT_SAVE        = `${BASE_URL}/save`;
const ENDPOINT_COLLECTIONS = `${BASE_URL}/collections`;

const lento = texto => `<speak><prosody rate="85%">${texto}</prosody></speak>`;

const ORDINALES = ['primera', 'segunda', 'tercera', 'cuarta', 'quinta'];

async function callBackend(url, body, timeoutMs = 8000) {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'ngrok-skip-browser-warning': 'true'
            },
            body: JSON.stringify(body),
            signal: ctrl.signal
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } finally {
        clearTimeout(t);
    }
}

async function callBackendGet(url, timeoutMs = 8000) {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
        const response = await fetch(url, {
            method: 'GET',
            headers: { 'ngrok-skip-browser-warning': 'true' },
            signal: ctrl.signal
        });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } finally {
        clearTimeout(t);
    }
}

function getSA(handlerInput) {
    return handlerInput.attributesManager.getSessionAttributes();
}

function setSA(handlerInput, attrs) {
    handlerInput.attributesManager.setSessionAttributes(attrs);
}

function clearState(sa) {
    delete sa.pendingResults;
    delete sa.pendingRecipeId;
    delete sa.pendingRecipeName;
    delete sa.awaitingCollection;
    delete sa.pendingCollectionName;
    delete sa.awaitingCreateConfirm;
}

const LaunchRequestHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'LaunchRequest';
    },
    handle(handlerInput) {
        return handlerInput.responseBuilder
            .speak('La skill está funcionando. ¿Qué ingredientes quieres buscar?')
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
                .speak('No he entendido los ingredientes. ¿Qué ingredientes quieres buscar?')
                .reprompt('¿Qué ingredientes quieres buscar?')
                .getResponse();
        }
        try {
            const datos = await callBackend(ENDPOINT_MATCH, { text: consulta, limit: 5 });
            const matched = datos?.query?.matched ?? [];
            const notFound = datos?.query?.not_found ?? [];
            const results = datos?.results ?? [];

            if (matched.length === 0) {
                const txt = notFound.length > 0
                    ? `No he reconocido los ingredientes: ${notFound.join(', ')}.`
                    : 'No he reconocido ningún ingrediente.';
                return handlerInput.responseBuilder.speak(txt).getResponse();
            }
            if (results.length === 0) {
                return handlerInput.responseBuilder
                    .speak(`He reconocido ${matched.join(', ')}, pero no he encontrado recetas.`)
                    .getResponse();
            }

            const top = results.slice(0, 5);
            const sa = getSA(handlerInput);
            clearState(sa);
            sa.pendingResults = top.map(r => ({ recipe_id: r.recipe_id, name: r.name }));
            setSA(handlerInput, sa);

            const aviso = notFound.length > 0 ? ` No he reconocido: ${notFound.join(', ')}.` : '';
            const listaRecetas = top.map((r, i) => `La ${ORDINALES[i]}, ${r.name}.`).join(' ');
            const intro = top.length === 1
                ? `He encontrado una receta con ${matched.join(', ')}.`
                : `He encontrado ${top.length} recetas con ${matched.join(', ')}.`;
            const texto = `${intro} ${listaRecetas}${aviso} ¿Cuál quieres guardar?`;

            return handlerInput.responseBuilder
                .speak(texto)
                .reprompt('Di el número de la receta que quieres guardar, por ejemplo: la primera.')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(`Error: ${error.name}. ${error.message}`)
                .getResponse();
        }
    }
};

const ElegirRecetaIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        if (Alexa.getIntentName(handlerInput.requestEnvelope) !== 'ElegirRecetaIntent') return false;
        const sa = getSA(handlerInput);
        return Array.isArray(sa.pendingResults) && sa.pendingResults.length > 0;
    },
    handle(handlerInput) {
        const numeroRaw = Alexa.getSlotValue(handlerInput.requestEnvelope, 'numero');
        const numero = parseInt(numeroRaw, 10);
        const sa = getSA(handlerInput);
        const results = sa.pendingResults ?? [];

        if (isNaN(numero) || numero < 1 || numero > results.length) {
            const max = results.length;
            return handlerInput.responseBuilder
                .speak(`Por favor, di un número entre uno y ${max}.`)
                .reprompt(`Di un número entre uno y ${max}.`)
                .getResponse();
        }

        const elegida = results[numero - 1];
        sa.pendingRecipeId = elegida.recipe_id;
        sa.pendingRecipeName = elegida.name;
        sa.awaitingCollection = true;
        setSA(handlerInput, sa);

        return handlerInput.responseBuilder
            .speak(`Has elegido ${elegida.name}. ¿En qué colección quieres guardarla?`)
            .reprompt('Di el nombre de la colección donde quieres guardar la receta.')
            .getResponse();
    }
};

const ElegirColeccionIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        if (Alexa.getIntentName(handlerInput.requestEnvelope) !== 'ElegirColeccionIntent') return false;
        const sa = getSA(handlerInput);
        return !!sa.awaitingCollection;
    },
    async handle(handlerInput) {
        const coleccion = Alexa.getSlotValue(handlerInput.requestEnvelope, 'coleccion');
        const sa = getSA(handlerInput);

        if (!coleccion || !coleccion.trim()) {
            return handlerInput.responseBuilder
                .speak('No he entendido el nombre de la colección. ¿En qué colección quieres guardarla?')
                .reprompt('Di el nombre de la colección.')
                .getResponse();
        }

        try {
            const r = await callBackend(ENDPOINT_SAVE, {
                recipe_id: sa.pendingRecipeId,
                collection_name: coleccion,
                create_if_missing: false
            });

            if (r.saved) {
                const nombreReceta = sa.pendingRecipeName ?? 'la receta';
                clearState(sa);
                setSA(handlerInput, sa);
                return handlerInput.responseBuilder
                    .speak(`He guardado ${nombreReceta} en tu colección ${r.saved.collection_name}.`)
                    .getResponse();
            }

            if (r.save_error === 'collection_not_found') {
                const nombres = (r.available_collections ?? []).map(c => c.name).join(', ');
                sa.pendingCollectionName = coleccion;
                sa.awaitingCreateConfirm = true;
                setSA(handlerInput, sa);
                return handlerInput.responseBuilder
                    .speak(`No tienes ninguna colección llamada ${coleccion}. Tus colecciones son: ${nombres}. ¿Quieres que cree una nueva colección llamada ${coleccion}?`)
                    .reprompt(`¿Creo la colección ${coleccion}? Di sí o no, o di el nombre de otra colección.`)
                    .getResponse();
            }

            return handlerInput.responseBuilder
                .speak(`No he podido guardar la receta. ${r.save_error ?? ''}`)
                .reprompt('¿En qué colección quieres guardarla?')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(`Error al guardar: ${error.name}. ${error.message}`)
                .getResponse();
        }
    }
};

const YesIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        if (Alexa.getIntentName(handlerInput.requestEnvelope) !== 'AMAZON.YesIntent') return false;
        const sa = getSA(handlerInput);
        return !!sa.awaitingCreateConfirm;
    },
    async handle(handlerInput) {
        const sa = getSA(handlerInput);
        try {
            const r = await callBackend(ENDPOINT_SAVE, {
                recipe_id: sa.pendingRecipeId,
                collection_name: sa.pendingCollectionName,
                create_if_missing: true
            });

            if (r.saved) {
                const nombreReceta = sa.pendingRecipeName ?? 'la receta';
                clearState(sa);
                setSA(handlerInput, sa);
                return handlerInput.responseBuilder
                    .speak(`He creado la colección ${r.saved.collection_name} y guardado ${nombreReceta} dentro.`)
                    .getResponse();
            }

            return handlerInput.responseBuilder
                .speak(`No he podido crear la colección. ${r.save_error ?? ''}`)
                .reprompt('¿En qué colección quieres guardarla?')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(`Error al crear la colección: ${error.name}. ${error.message}`)
                .getResponse();
        }
    }
};

const NoIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        if (Alexa.getIntentName(handlerInput.requestEnvelope) !== 'AMAZON.NoIntent') return false;
        const sa = getSA(handlerInput);
        return !!sa.awaitingCreateConfirm;
    },
    handle(handlerInput) {
        const sa = getSA(handlerInput);
        delete sa.pendingCollectionName;
        delete sa.awaitingCreateConfirm;
        setSA(handlerInput, sa);
        return handlerInput.responseBuilder
            .speak('De acuerdo. ¿En qué colección quieres guardarla?')
            .reprompt('Di el nombre de la colección donde quieres guardar la receta.')
            .getResponse();
    }
};

const CancelOrStopIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        const name = Alexa.getIntentName(handlerInput.requestEnvelope);
        return name === 'AMAZON.CancelIntent' || name === 'AMAZON.StopIntent';
    },
    handle(handlerInput) {
        const sa = getSA(handlerInput);
        clearState(sa);
        setSA(handlerInput, sa);
        return handlerInput.responseBuilder
            .speak('De acuerdo, hasta luego.')
            .getResponse();
    }
};

const FallbackIntentHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'IntentRequest'
            && Alexa.getIntentName(handlerInput.requestEnvelope) === 'AMAZON.FallbackIntent';
    },
    handle(handlerInput) {
        return handlerInput.responseBuilder
            .speak('No te he entendido. ¿Puedes repetirlo?')
            .reprompt('¿Puedes repetirlo?')
            .getResponse();
    }
};

const CatchAllIntentHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'IntentRequest';
    },
    handle(handlerInput) {
        const intentName = Alexa.getIntentName(handlerInput.requestEnvelope);
        console.error(`Intent sin handler aplicable: ${intentName}`);
        return handlerInput.responseBuilder
            .speak(`<speak><prosody rate="60%">No sé cómo manejar el intent ${intentName} en este momento.</prosody></speak>`)
            .reprompt('¿Qué quieres hacer?')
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
            .speak(`Error: ${error.name}. ${error.message}`)
            .getResponse();
    }
};

export const handler = Alexa.SkillBuilders.custom()
    .addRequestHandlers(
        LaunchRequestHandler,
        ConsultarIntentHandler,
        ElegirRecetaIntentHandler,
        ElegirColeccionIntentHandler,
        YesIntentHandler,
        NoIntentHandler,
        CancelOrStopIntentHandler,
        FallbackIntentHandler,
        CatchAllIntentHandler,
        SessionEndedRequestHandler
    )
    .addErrorHandlers(ErrorHandler)
    .lambda();
