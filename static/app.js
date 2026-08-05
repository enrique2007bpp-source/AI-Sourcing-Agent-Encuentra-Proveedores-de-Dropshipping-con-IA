/**
 * app.js - Lógica del frontend del AI Sourcing Agent
 * 
 * Maneja la interacción del usuario con la interfaz tipo chat,
 * envía consultas a la API y renderiza los resultados de forma visual.
 */

// URL base de la API (mismo servidor)
const API_BASE = window.location.origin;

// Estado de la aplicación
let procesando = false;

/**
 * Usa un ejemplo predefinido como consulta
 */
function usarEjemplo(boton) {
    const input = document.getElementById('queryInput');
    input.value = boton.textContent;
    input.focus();
}

/**
 * Envía la consulta del usuario a la API
 */
async function enviarConsulta(event) {
    event.preventDefault();

    if (procesando) return;

    const input = document.getElementById('queryInput');
    const query = input.value.trim();

    if (!query) return;

    // Limpiar input
    input.value = '';
    procesando = true;
    actualizarBotonEnvio();

    // Mostrar mensaje del usuario
    agregarMensajeUsuario(query);

    // Mostrar indicador de carga
    const loadingId = agregarMensajeCarga();

    try {
        const response = await fetch(`${API_BASE}/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: query }),
        });

        // Eliminar indicador de carga
        eliminarMensaje(loadingId);

        if (!response.ok) {
            const error = await response.json().catch(() => ({}));
            throw new Error(error.detail?.mensaje || `Error del servidor (${response.status})`);
        }

        const data = await response.json();
        agregarResultado(data);

    } catch (error) {
        eliminarMensaje(loadingId);
        agregarMensajeError(error.message || 'Error de conexión con el servidor');
    } finally {
        procesando = false;
        actualizarBotonEnvio();
    }
}

/**
 * Actualiza el estado visual del botón de envío
 */
function actualizarBotonEnvio() {
    const btn = document.getElementById('sendBtn');
    btn.disabled = procesando;
}

/**
 * Agrega un mensaje del usuario al chat
 */
function agregarMensajeUsuario(texto) {
    const chatArea = document.getElementById('chatArea');

    const div = document.createElement('div');
    div.className = 'message user-message';
    div.innerHTML = `
        <div class="message-avatar">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
                <circle cx="12" cy="7" r="4"/>
            </svg>
        </div>
        <div class="message-content">
            <p>${escapeHTML(texto)}</p>
        </div>
    `;

    chatArea.appendChild(div);
    scrollAlFinal();
}

/**
 * Agrega un indicador de carga al chat
 */
function agregarMensajeCarga() {
    const chatArea = document.getElementById('chatArea');
    const id = 'loading-' + Date.now();

    const div = document.createElement('div');
    div.className = 'message loading-message';
    div.id = id;
    div.innerHTML = `
        <div class="message-avatar" style="background: rgba(59,130,246,0.1); color: #60a5fa;">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="11" cy="11" r="8"/>
                <path d="m21 21-4.35-4.35"/>
            </svg>
        </div>
        <div class="message-content">
            <div class="loading-dots">
                <div class="dot"></div>
                <div class="dot"></div>
                <div class="dot"></div>
                <span class="loading-text">Buscando y evaluando proveedores...</span>
            </div>
        </div>
    `;

    chatArea.appendChild(div);
    scrollAlFinal();
    return id;
}

/**
 * Elimina un mensaje por ID
 */
function eliminarMensaje(id) {
    const elem = document.getElementById(id);
    if (elem) elem.remove();
}

/**
 * Agrega un mensaje de error al chat
 */
function agregarMensajeError(mensaje) {
    const chatArea = document.getElementById('chatArea');

    const div = document.createElement('div');
    div.className = 'message result-message';
    div.innerHTML = `
        <div class="message-avatar" style="background: rgba(239,68,68,0.1); color: #ef4444;">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <line x1="15" y1="9" x2="9" y2="15"/>
                <line x1="9" y1="9" x2="15" y2="15"/>
            </svg>
        </div>
        <div class="message-content">
            <div class="error-box">
                <strong>Error:</strong> ${escapeHTML(mensaje)}
            </div>
        </div>
    `;

    chatArea.appendChild(div);
    scrollAlFinal();
}

/**
 * Renderiza el resultado completo del análisis
 */
function agregarResultado(data) {
    const chatArea = document.getElementById('chatArea');

    const div = document.createElement('div');
    div.className = 'message result-message';

    let contenidoHTML = `
        <div class="message-avatar">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                <polyline points="22 4 12 14.01 9 11.01"/>
            </svg>
        </div>
        <div class="message-content">
    `;

    // Interpretación de la consulta
    if (data.interpretacion) {
        contenidoHTML += renderInterpretacion(data.interpretacion);
    }

    // Sin resultados
    if (data.status === 'sin_resultados') {
        contenidoHTML += `
            <div class="error-box" style="background: rgba(245,158,11,0.1); border-color: rgba(245,158,11,0.3); color: #fcd34d;">
                ${escapeHTML(data.mensaje || 'No se encontraron proveedores.')}
            </div>
        `;
    } else {
        // Mejor proveedor
        if (data.best_supplier) {
            contenidoHTML += `<div class="result-section"><h3>Mejor Proveedor Recomendado</h3>`;
            contenidoHTML += renderSupplierCard(data.best_supplier, true);
            contenidoHTML += `</div>`;
        }

        // Alternativas
        if (data.alternatives && data.alternatives.length > 0) {
            contenidoHTML += `<div class="result-section"><h3>Alternativas (${data.alternatives.length})</h3>`;
            for (const alt of data.alternatives) {
                contenidoHTML += renderSupplierCard(alt, false);
            }
            contenidoHTML += `</div>`;
        }

        // Razonamiento
        if (data.reasoning) {
            contenidoHTML += `
                <div class="result-section">
                    <h3>Razonamiento</h3>
                    <div class="reasoning-box">${formatearRazonamiento(data.reasoning)}</div>
                </div>
            `;
        }

        // Tiempo de procesamiento
        if (data.tiempo_procesamiento) {
            contenidoHTML += `
                <p style="font-size: 11px; color: var(--text-muted); margin-top: 12px;">
                    Analisis completado en ${data.tiempo_procesamiento}s 
                    | ${data.total_proveedores_analizados || 0} proveedores analizados
                </p>
            `;
        }
    }

    contenidoHTML += `</div>`;
    div.innerHTML = contenidoHTML;

    chatArea.appendChild(div);
    scrollAlFinal();

    // Animar barras de score
    setTimeout(() => {
        div.querySelectorAll('.score-bar-fill').forEach(bar => {
            bar.style.width = bar.dataset.score + '%';
        });
    }, 100);
}

/**
 * Renderiza la interpretación de la consulta
 */
function renderInterpretacion(interp) {
    let html = '<div class="interpretation-box">';

    if (interp.producto) {
        html += `
            <div class="interp-item">
                <span class="interp-label">Producto:</span>
                <span class="interp-value">${escapeHTML(interp.producto)}</span>
            </div>
        `;
    }

    if (interp.categoria) {
        html += `
            <div class="interp-item">
                <span class="interp-label">Categoria:</span>
                <span class="interp-value">${escapeHTML(interp.categoria)}</span>
            </div>
        `;
    }

    if (interp.mercado) {
        html += `
            <div class="interp-item">
                <span class="interp-label">Mercado:</span>
                <span class="interp-value">${escapeHTML(interp.mercado)}</span>
            </div>
        `;
    }

    if (interp.preferencias && Object.keys(interp.preferencias).length > 0) {
        const prefs = Object.entries(interp.preferencias)
            .map(([k, v]) => `${k}: ${v}`)
            .join(', ');
        html += `
            <div class="interp-item">
                <span class="interp-label">Preferencias:</span>
                <span class="interp-value">${escapeHTML(prefs)}</span>
            </div>
        `;
    }

    html += '</div>';
    return html;
}

/**
 * Renderiza la tarjeta de un proveedor
 */
function renderSupplierCard(supplier, esMejor) {
    const score = supplier.trust_score || 0;
    const scoreClass = score >= 70 ? 'score-high' : score >= 40 ? 'score-medium' : 'score-low';

    let html = `<div class="supplier-card ${esMejor ? 'best' : ''} ${scoreClass}">`;

    // Header con nombre y score
    html += `
        <div class="supplier-header">
            <div>
                <div class="supplier-name">${escapeHTML(supplier.nombre || 'Proveedor')}</div>
                ${supplier.localizacion ? `<div class="supplier-location">${escapeHTML(supplier.localizacion)}</div>` : ''}
                ${supplier.web ? `<a href="${escapeHTML(supplier.web)}" target="_blank" rel="noopener" class="supplier-link">${escapeHTML(supplier.web)}</a>` : ''}
            </div>
            <div class="score-container ${scoreClass}">
                <div class="score-value">${score}</div>
                <div class="score-label">Trust Score</div>
            </div>
        </div>
    `;

    // Barra de score
    html += `
        <div class="score-bar">
            <div class="score-bar-fill" data-score="${score}" style="width: 0%"></div>
        </div>
    `;

    // Descripción
    if (supplier.descripcion) {
        html += `<p style="font-size: 13px; color: var(--text-secondary); margin-bottom: 10px;">${escapeHTML(supplier.descripcion)}</p>`;
    }

    // Pros y contras
    const pros = supplier.pros || [];
    const contras = supplier.contras || [];

    if (pros.length > 0 || contras.length > 0) {
        html += '<div class="pros-contras">';

        if (pros.length > 0) {
            html += '<div class="pros-list"><h4>Pros</h4><ul>';
            for (const pro of pros.slice(0, 4)) {
                html += `<li>${escapeHTML(pro)}</li>`;
            }
            html += '</ul></div>';
        }

        if (contras.length > 0) {
            html += '<div class="contras-list"><h4>Contras</h4><ul>';
            for (const contra of contras.slice(0, 4)) {
                html += `<li>${escapeHTML(contra)}</li>`;
            }
            html += '</ul></div>';
        }

        html += '</div>';
    }

    // Meta información
    const metaItems = [];
    if (supplier.tiempo_envio) metaItems.push(`<strong>Envio:</strong> ${escapeHTML(supplier.tiempo_envio)}`);
    if (supplier.moq) metaItems.push(`<strong>MOQ:</strong> ${escapeHTML(String(supplier.moq))}`);
    if (supplier.nivel_confianza) metaItems.push(`<strong>Confianza:</strong> ${escapeHTML(supplier.nivel_confianza)}`);

    if (metaItems.length > 0) {
        html += '<div class="supplier-meta">';
        for (const item of metaItems) {
            html += `<span class="meta-item">${item}</span>`;
        }
        html += '</div>';
    }

    html += '</div>';
    return html;
}

/**
 * Formatea el texto de razonamiento para HTML
 */
function formatearRazonamiento(texto) {
    if (!texto) return '';

    return texto
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/^  - /gm, '&nbsp;&nbsp;&bull; ')
        .replace(/\n/g, '<br>');
}

/**
 * Escapa HTML para prevenir XSS
 */
function escapeHTML(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
}

/**
 * Hace scroll hasta el final del chat
 */
function scrollAlFinal() {
    const chatArea = document.getElementById('chatArea');
    setTimeout(() => {
        chatArea.scrollTop = chatArea.scrollHeight;
    }, 50);
}

// Permitir envío con Enter
document.addEventListener('DOMContentLoaded', () => {
    const input = document.getElementById('queryInput');
    if (input) {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                document.getElementById('queryForm').dispatchEvent(new Event('submit'));
            }
        });
    }
});
