import Alexa from 'ask-sdk-core';

const BASE_URL = 'https://nf0onnbi1j.execute-api.us-east-1.amazonaws.com';
const ENDPOINT_MATCH       = `${BASE_URL}/match-text`;
const ENDPOINT_SAVE        = `${BASE_URL}/save`;
const ENDPOINT_COLLECTIONS = `${BASE_URL}/collections`;

const PAGE_SIZE = 5;

const ORDINALES = ['primera', 'segunda', 'tercera', 'cuarta', 'quinta'];

const NUM_PALABRA = ['cero', 'una', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve', 'diez'];
const numTxt = n => (n >= 0 && n < NUM_PALABRA.length) ? NUM_PALABRA[n] : String(n);

const FRASES_INTRO_PLURAL = [
    'He encontrado {n} recetas con {ing}.',
    'Tengo {n} recetas con {ing}.',
    'Aquí van {n} recetas con {ing}.',
    'Te propongo {n} recetas con {ing}.',
];
const FRASES_INTRO_SINGULAR = [
    'He encontrado una receta con {ing}.',
    'Tengo una receta con {ing}.',
    'Solo una receta cuadra con {ing}.',
];
const FRASES_PEDIR_NUMERO = [
    '¿Cuál quieres guardar?',
    'Dime cuál te interesa.',
    '¿Con cuál te quedas?',
];
const FRASES_NO_MAS = [
    'No tengo más recetas para esos ingredientes.',
    'Eso es todo lo que tengo con esos ingredientes.',
    'No hay más resultados.',
];

const pick = arr => arr[Math.floor(Math.random() * arr.length)];

function escapeXml(s) {
    return String(s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
}

const SPEECH_RATE = '90%';
function speakSSML(inner) {
    return `<speak><prosody rate="${SPEECH_RATE}">${inner}</prosody></speak>`;
}
function say(plain) {
    return speakSSML(escapeXml(plain));
}

const PAUSA_CORTA = '<break time="250ms"/>';
const PAUSA_MEDIA = '<break time="450ms"/>';

async function callBackend(url, body, timeoutMs = 8000) {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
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
    delete sa.pendingMatched;
    delete sa.pendingNotFound;
    delete sa.pendingQuery;
    delete sa.pendingOffset;
    delete sa.pendingHasMore;
    delete sa.pendingRecipeId;
    delete sa.pendingRecipeName;
    delete sa.awaitingCollection;
    delete sa.pendingCollectionName;
    delete sa.awaitingCreateConfirm;
}

function buildResultsSSML({ results, matched, notFound, hasMore, offset }) {
    const ing = matched.join(', ');
    const n = results.length;
    const totalIng = matched.length;
    const introTpl = n === 1 ? pick(FRASES_INTRO_SINGULAR) : pick(FRASES_INTRO_PLURAL);
    const intro = introTpl.replace('{n}', numTxt(n)).replace('{ing}', escapeXml(ing));

    // Indicar cobertura: si todas las recetas cubren los N ingredientes pedidos,
    // no decimos nada; si no, decimos cuántos cubre la primera (la mejor).
    const bestMatched = results.length > 0 ? (results[0].matched_count ?? totalIng) : totalIng;
    const cobertura = (totalIng > 1 && bestMatched < totalIng)
        ? ` La mejor cubre ${numTxt(bestMatched)} de tus ${numTxt(totalIng)} ingredientes.`
        : '';

    const lista = results.map((r, i) =>
        `La <emphasis level="moderate">${ORDINALES[i]}</emphasis>${PAUSA_CORTA} ${escapeXml(r.name)}.`
    ).join(' ');

    const aviso = (notFound && notFound.length > 0 && offset === 0)
        ? ` ${PAUSA_MEDIA} No he reconocido: ${escapeXml(notFound.join(', '))}.`
        : '';
    const continuacion = hasMore
        ? ` ${PAUSA_MEDIA} Si quieres más, di "siguiente".`
        : '';
    const peticion = ` ${PAUSA_MEDIA} ${pick(FRASES_PEDIR_NUMERO)}`;

    return speakSSML(`${intro}${cobertura} ${PAUSA_MEDIA} ${lista}${aviso}${continuacion}${peticion}`);
}

const LaunchRequestHandler = {
    canHandle(handlerInput) {
        return Alexa.getRequestType(handlerInput.requestEnvelope) === 'LaunchRequest';
    },
    handle(handlerInput) {
        return handlerInput.responseBuilder
            .speak(speakSSML(`Bienvenido a <emphasis level="moderate">Termovoz</emphasis>. ${PAUSA_CORTA} ¿Qué ingredientes tienes?`))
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
                .speak(say('No he entendido los ingredientes. ¿Qué ingredientes quieres buscar?'))
                .reprompt('¿Qué ingredientes quieres buscar?')
                .getResponse();
        }
        try {
            const datos = await callBackend(ENDPOINT_MATCH, { text: consulta, limit: PAGE_SIZE, offset: 0 });
            const matched = datos?.query?.matched ?? [];
            const notFound = datos?.query?.not_found ?? [];
            const results = datos?.results ?? [];
            const hasMore = datos?.query?.has_more ?? false;

            if (matched.length === 0) {
                const txt = notFound.length > 0
                    ? `No he reconocido los ingredientes: ${notFound.join(', ')}.`
                    : 'No he reconocido ningún ingrediente.';
                return handlerInput.responseBuilder.speak(say(txt)).reprompt('Dime otros ingredientes.').getResponse();
            }
            if (results.length === 0) {
                return handlerInput.responseBuilder
                    .speak(say(`He reconocido ${matched.join(', ')}, pero no he encontrado recetas.`))
                    .reprompt('Prueba con otros ingredientes.')
                    .getResponse();
            }

            const sa = getSA(handlerInput);
            clearState(sa);
            sa.pendingResults = results.map(r => ({ recipe_id: r.recipe_id, name: r.name, matched_count: r.matched_count }));
            sa.pendingMatched = matched;
            sa.pendingNotFound = notFound;
            sa.pendingQuery = consulta;
            sa.pendingOffset = 0;
            sa.pendingHasMore = hasMore;
            setSA(handlerInput, sa);

            const ssml = buildResultsSSML({ results, matched, notFound, hasMore, offset: 0 });
            return handlerInput.responseBuilder
                .speak(ssml)
                .reprompt('Di el número de la receta que quieres guardar, por ejemplo: la primera. O di "siguiente" para más recetas.')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(say(`Error: ${error.name}. ${error.message}`))
                .getResponse();
        }
    }
};

const RepetirIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        const name = Alexa.getIntentName(handlerInput.requestEnvelope);
        if (name !== 'RepetirIntent' && name !== 'AMAZON.RepeatIntent') return false;
        const sa = getSA(handlerInput);
        return Array.isArray(sa.pendingResults) && sa.pendingResults.length > 0;
    },
    handle(handlerInput) {
        const sa = getSA(handlerInput);
        const ssml = buildResultsSSML({
            results: sa.pendingResults,
            matched: sa.pendingMatched ?? [],
            notFound: sa.pendingNotFound ?? [],
            hasMore: sa.pendingHasMore ?? false,
            offset: sa.pendingOffset ?? 0,
        });
        return handlerInput.responseBuilder
            .speak(ssml)
            .reprompt('Di el número de la receta que quieres guardar.')
            .getResponse();
    }
};

const SiguienteIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        const name = Alexa.getIntentName(handlerInput.requestEnvelope);
        if (name !== 'SiguienteIntent' && name !== 'AMAZON.NextIntent') return false;
        const sa = getSA(handlerInput);
        return !!sa.pendingQuery;
    },
    async handle(handlerInput) {
        const sa = getSA(handlerInput);
        if (!sa.pendingHasMore) {
            return handlerInput.responseBuilder
                .speak(say(`${pick(FRASES_NO_MAS)} ¿Quieres elegir alguna de las anteriores o probar con otros ingredientes?`))
                .reprompt('Di el número de una receta o dime nuevos ingredientes.')
                .getResponse();
        }
        const newOffset = (sa.pendingOffset ?? 0) + PAGE_SIZE;
        try {
            const datos = await callBackend(ENDPOINT_MATCH, {
                text: sa.pendingQuery,
                limit: PAGE_SIZE,
                offset: newOffset,
            });
            const matched = datos?.query?.matched ?? sa.pendingMatched ?? [];
            const results = datos?.results ?? [];
            const hasMore = datos?.query?.has_more ?? false;

            if (results.length === 0) {
                sa.pendingHasMore = false;
                setSA(handlerInput, sa);
                return handlerInput.responseBuilder
                    .speak(say(`${pick(FRASES_NO_MAS)} ¿Quieres elegir alguna de las anteriores?`))
                    .reprompt('Di el número de una receta.')
                    .getResponse();
            }

            sa.pendingResults = results.map(r => ({ recipe_id: r.recipe_id, name: r.name, matched_count: r.matched_count }));
            sa.pendingMatched = matched;
            sa.pendingOffset = newOffset;
            sa.pendingHasMore = hasMore;
            setSA(handlerInput, sa);

            const ssml = buildResultsSSML({ results, matched, notFound: [], hasMore, offset: newOffset });
            return handlerInput.responseBuilder
                .speak(ssml)
                .reprompt('Di el número de la receta que quieres guardar.')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(say(`Error al pedir más recetas: ${error.name}. ${error.message}`))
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
    async handle(handlerInput) {
        const sa = getSA(handlerInput);
        const results = sa.pendingResults ?? [];

        // Preferimos la resolucion canonica del custom slot (OrdinalReceta -> "1".."5")
        // y caemos al raw value si por alguna razon no hay resolucion.
        const slot = handlerInput.requestEnvelope.request.intent?.slots?.numero;
        let numero = NaN;
        const resolved = slot?.resolutions?.resolutionsPerAuthority?.[0]?.values?.[0]?.value?.name;
        if (resolved) {
            numero = parseInt(resolved, 10);
        } else if (slot?.value) {
            numero = parseInt(slot.value, 10);
        }

        if (isNaN(numero) || numero < 1 || numero > results.length) {
            const max = results.length;
            return handlerInput.responseBuilder
                .speak(say(`Por favor, di un número entre uno y ${numTxt(max)}, o di "la primera", "la segunda", etcétera.`))
                .reprompt(`Di un número entre uno y ${numTxt(max)}.`)
                .getResponse();
        }

        const elegida = results[numero - 1];
        sa.pendingRecipeId = elegida.recipe_id;
        sa.pendingRecipeName = elegida.name;
        sa.awaitingCollection = true;
        setSA(handlerInput, sa);

        let ingTexto = '';
        try {
            const matched = sa.pendingMatched ?? [];
            const exclude = encodeURIComponent(matched.join(','));
            const ing = await callBackendGet(`${BASE_URL}/recipe/${encodeURIComponent(elegida.recipe_id)}/ingredients?exclude=${exclude}&limit=6`);
            const nombres = (ing.ingredients ?? []).map(i => escapeXml(i.name));
            const restantes = ing.remaining_count ?? 0;
            if (nombres.length > 0) {
                const cola = restantes > 0
                    ? ` y ${numTxt(restantes)} ingrediente${restantes === 1 ? '' : 's'} más`
                    : '';
                ingTexto = ` ${PAUSA_CORTA} Lleva ${nombres.join(', ')}${cola}.`;
            }
        } catch (error) {
            console.error('Error obteniendo ingredientes:', error);
        }

        const inner = `Has elegido <emphasis level="moderate">${escapeXml(elegida.name)}</emphasis>.${ingTexto} ${PAUSA_MEDIA} ¿En qué colección quieres guardarla?`;
        return handlerInput.responseBuilder
            .speak(speakSSML(inner))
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
                .speak(say('No he entendido el nombre de la colección. ¿En qué colección quieres guardarla?'))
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
                    .speak(speakSSML(`Hecho. He guardado <emphasis level="moderate">${escapeXml(nombreReceta)}</emphasis> en tu colección ${escapeXml(r.saved.collection_name)}.`))
                    .getResponse();
            }

            if (r.save_error === 'collection_not_found') {
                const nombres = (r.available_collections ?? []).map(c => c.name).join(', ');
                sa.pendingCollectionName = coleccion;
                sa.awaitingCreateConfirm = true;
                setSA(handlerInput, sa);
                return handlerInput.responseBuilder
                    .speak(say(`No tienes ninguna colección llamada ${coleccion}. Tus colecciones son: ${nombres}. ¿Quieres que cree una nueva colección llamada ${coleccion}?`))
                    .reprompt(`¿Creo la colección ${coleccion}? Di sí o no, o di el nombre de otra colección.`)
                    .getResponse();
            }

            return handlerInput.responseBuilder
                .speak(say(`No he podido guardar la receta. ${r.save_error ?? ''}`))
                .reprompt('¿En qué colección quieres guardarla?')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(say(`Error al guardar: ${error.name}. ${error.message}`))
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
                    .speak(speakSSML(`He creado la colección <emphasis level="moderate">${escapeXml(r.saved.collection_name)}</emphasis> y guardado ${escapeXml(nombreReceta)} dentro.`))
                    .getResponse();
            }

            return handlerInput.responseBuilder
                .speak(say(`No he podido crear la colección. ${r.save_error ?? ''}`))
                .reprompt('¿En qué colección quieres guardarla?')
                .getResponse();
        } catch (error) {
            console.error('Error:', error);
            return handlerInput.responseBuilder
                .speak(say(`Error al crear la colección: ${error.name}. ${error.message}`))
                .getResponse();
        }
    }
};

const NoIntentHandler = {
    canHandle(handlerInput) {
        if (Alexa.getRequestType(handlerInput.requestEnvelope) !== 'IntentRequest') return false;
        if (Alexa.getIntentName(handlerInput.requestEnvelope) !== 'AMAZON.NoIntent') return false;
        const sa = getSA(handlerInput);
        return !!sa.awaitingCreateConfirm
            || !!sa.awaitingCollection
            || (Array.isArray(sa.pendingResults) && sa.pendingResults.length > 0);
    },
    handle(handlerInput) {
        const sa = getSA(handlerInput);

        // Caso 1: estabamos confirmando crear una coleccion nueva -> no crear, volver a pedir coleccion.
        if (sa.awaitingCreateConfirm) {
            delete sa.pendingCollectionName;
            delete sa.awaitingCreateConfirm;
            setSA(handlerInput, sa);
            return handlerInput.responseBuilder
                .speak(say('De acuerdo. ¿En qué colección quieres guardarla?'))
                .reprompt('Di el nombre de la colección donde quieres guardar la receta.')
                .getResponse();
        }

        // Caso 2: habiamos elegido receta y preguntabamos por la coleccion -> no quiere guardarla -> cerrar.
        if (sa.awaitingCollection) {
            clearState(sa);
            setSA(handlerInput, sa);
            return handlerInput.responseBuilder
                .speak(say('De acuerdo, no la guardo. ¡Hasta luego!'))
                .withShouldEndSession(true)
                .getResponse();
        }

        // Caso 3: habia recetas listadas y no quiere elegir ninguna -> cerrar.
        clearState(sa);
        setSA(handlerInput, sa);
        return handlerInput.responseBuilder
            .speak(say('De acuerdo, no guardo ninguna receta. ¡Hasta luego!'))
            .withShouldEndSession(true)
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
            .speak(say('De acuerdo, hasta luego.'))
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
            .speak(say('No te he entendido. ¿Puedes repetirlo?'))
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
            .speak(say(`No sé cómo manejar el intent ${intentName} en este momento.`))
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
            .speak(say(`Error: ${error.name}. ${error.message}`))
            .getResponse();
    }
};

export const handler = Alexa.SkillBuilders.custom()
    .addRequestHandlers(
        LaunchRequestHandler,
        ConsultarIntentHandler,
        RepetirIntentHandler,
        SiguienteIntentHandler,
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
