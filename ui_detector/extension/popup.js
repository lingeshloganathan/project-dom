let detectedButtons = [];
let detectedLinks = [];
let currentTabUrl = "";

// Hide download button initially
document.getElementById("downloadCsv").style.display = "none";

// ---------------------- GET DOM BUTTON + URL ----------------------
async function getDOMButtons(tabId) {
    return new Promise(resolve => {
        chrome.scripting.executeScript({
            target: { tabId },
            func: () => {
                return [...document.querySelectorAll(
                    "button, input[type='button'], input[type='submit'], [role='button'], [onclick], [data-href], [formaction]"
                )].map(btn => {
                    const r = btn.getBoundingClientRect();
                    return {
                        text: btn.innerText || btn.value || "",
                        href: btn.getAttribute("href") ||
                              btn.getAttribute("formaction") ||
                              btn.getAttribute("data-href") ||
                              btn.getAttribute("onclick") ||
                              "",
                        x: r.left, y: r.top, width: r.width, height: r.height
                    };
                });
            }
        }, res => resolve(res[0].result));
    });
}

// ---------------------- GET DOM LINKS ----------------------
async function getDOMLinks(tabId) {
    return new Promise(resolve => {
        chrome.scripting.executeScript({
            target: { tabId },
            func: () => {
                return [...document.querySelectorAll("a")].map(a => {
                    const rect = a.getBoundingClientRect();
                    return {
                        text: a.innerText.trim(),
                        href: a.href || "",
                        x: rect.left,
                        y: rect.top,
                        width: rect.width,
                        height: rect.height
                    };
                });
            }
        }, res => resolve(res[0].result));
    });
}

// ---------------------- GET NEXT FILE NAME ----------------------
function getNextFileName(baseName) {
    return new Promise(resolve => {
        chrome.storage.local.get(["fileCounters"], data => {
            let counters = data.fileCounters || {};
            counters[baseName] = (counters[baseName] || 0) + 1;

            chrome.storage.local.set({ fileCounters: counters }, () => {
                const n = counters[baseName];
                const finalName = n === 1 ? `${baseName}.csv` : `${baseName}${n}.csv`;
                resolve(finalName);
            });
        });
    });
}

// ---------------------- MATCH AI + DOM BUTTONS ----------------------
function matchAIButtons(aiButtons, domButtons) {
    return aiButtons.map(ai => {
        const found = domButtons.find(dom => {
            const textMatch = dom.text.toLowerCase().includes(ai.text.toLowerCase());
            const closeX = Math.abs(dom.x - ai.x) < 60;
            const closeY = Math.abs(dom.y - ai.y) < 60;
            return textMatch || (closeX && closeY);
        });

        return {
            name: ai.text,
            href: found ? (found.href || "") : "",
            type: "button",
            ai_x: ai.x,
            ai_y: ai.y,
            dom_x: found ? found.x : "",
            dom_y: found ? found.y : "",
            width: found ? found.width : "",
            height: found ? found.height : ""
        };
    });
}

// ---------------------- SCAN BUTTON ----------------------
document.getElementById("scan").onclick = async () => {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    currentTabUrl = tab.url;

    document.getElementById("downloadCsv").style.display = "none"; // hide before scan

    chrome.tabs.captureVisibleTab(null, { format: "png" }, async (imageBase64) => {

        const aiRes = await fetch("http://127.0.0.1:5000/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: imageBase64 })
        });

        const aiData = await aiRes.json();
        const aiButtons = aiData.buttons || [];

        const domButtons = await getDOMButtons(tab.id);
        const domLinks = await getDOMLinks(tab.id);

        detectedButtons = matchAIButtons(aiButtons, domButtons);

        detectedLinks = domLinks.map(l => ({
            name: l.text,
            href: l.href,
            type: "link",
            ai_x: "",
            ai_y: "",
            dom_x: l.x,
            dom_y: l.y,
            width: l.width,
            height: l.height
        }));

        document.getElementById("output").textContent = JSON.stringify(
            { buttons: detectedButtons, links: detectedLinks },
            null, 2
        );

        // SHOW download button NOW
        document.getElementById("downloadCsv").style.display = "block";
    });
};

// ---------------------- DOWNLOAD CSV ----------------------
document.getElementById("downloadCsv").onclick = async () => {

    const headers = [
        "name", "href", "type",
        "ai_x", "ai_y", 
        "dom_x", "dom_y",
        "width", "height"
    ];

    let csv = headers.join(",") + "\n";

    [...detectedButtons, ...detectedLinks].forEach(item => {
        csv += [
            `"${item.name}"`,
            item.href,
            item.type,
            item.ai_x,
            item.ai_y,
            item.dom_x,
            item.dom_y,
            item.width,
            item.height
        ].join(",") + "\n";
    });

    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const baseName = new URL(currentTabUrl).hostname.split(".")[0];
    const finalFileName = await getNextFileName(baseName);

    chrome.downloads.download({
        url,
        filename: finalFileName,
        saveAs: false
    });
};






// let detectedButtons = [];
// let detectedLinks = [];
// let currentTabUrl = "";

// // Hide download button initially
// document.getElementById("downloadCsv").style.display = "none";

// // ---------------------- UNIVERSAL FULL-PAGE BUTTON+LINK EXTRACTOR ----------------------
// function extractAllButtonsAndLinksWithScroll() {
//     return new Promise(async resolve => {

//         const results = new Map();

//         // Normalize key to avoid duplicates
//         const key = (el) =>
//             (el.innerText || el.value || "").trim() +
//             "|" + el.getBoundingClientRect().x +
//             "|" + el.getBoundingClientRect().y;

//         // ADD element
//         function add(el, type) {
//             const rect = el.getBoundingClientRect();

//             const element = {
//                 name: el.innerText?.trim() || el.value || "",
//                 href: el.getAttribute("href") ||
//                       el.getAttribute("formaction") ||
//                       el.getAttribute("data-href") ||
//                       el.getAttribute("onclick") ||
//                       "",
//                 type,
//                 x: rect.left,
//                 y: rect.top + window.scrollY,
//                 width: rect.width,
//                 height: rect.height
//             };

//             results.set(key(el), element);
//         }

//         // SCAN the document or shadowRoot
//         function scanDocument(doc) {

//             // 1. REAL BUTTON TAGS
//             doc.querySelectorAll("button, input[type='button'], input[type='submit']")
//                 .forEach(el => add(el, "button"));

//             // 2. FRAMEWORK / JS BUTTONS
//             doc.querySelectorAll(
//                 "[role='button'], .btn, .button, a.btn, a.button, " +
//                 "div[onclick], span[onclick], [data-href], [formaction]"
//             ).forEach(el => add(el, "button"));

//             // 3. ALL LINKS
//             doc.querySelectorAll("a[href]")
//                 .forEach(el => add(el, "link"));

//             // 4. Shadow DOM
//             doc.querySelectorAll("*").forEach(el => {
//                 if (el.shadowRoot) scanDocument(el.shadowRoot);
//             });

//             // 5. IFRAMES (same-origin only)
//             doc.querySelectorAll("iframe").forEach(frame => {
//                 try {
//                     if (frame.contentDocument) scanDocument(frame.contentDocument);
//                 } catch {}
//             });
//         }

//         // AUTO-SCROLL & SCAN FULL PAGE
//         let lastY = -1;
//         while (window.scrollY !== lastY) {
//             lastY = window.scrollY;

//             scanDocument(document);

//             window.scrollBy(0, window.innerHeight * 0.9);
//             await new Promise(r => setTimeout(r, 500));
//         }

//         // Return unique elements
//         resolve([...results.values()]);
//     });
// }

// // ---------------------- EXECUTE EXTRACTOR ----------------------
// async function getAllDOMElements(tabId) {
//     return new Promise(resolve => {
//         chrome.scripting.executeScript({
//             target: { tabId },
//             func: extractAllButtonsAndLinksWithScroll
//         }, res => resolve(res[0].result));
//     });
// }

// // ---------------------- AUTO FILENAME INCREMENT ----------------------
// function getNextFileName(baseName) {
//     return new Promise(resolve => {
//         chrome.storage.local.get(["fileCounters"], data => {
//             let counters = data.fileCounters || {};
//             counters[baseName] = (counters[baseName] || 0) + 1;

//             chrome.storage.local.set({ fileCounters: counters }, () => {
//                 const n = counters[baseName];
//                 resolve(n === 1 ? `${baseName}.csv` : `${baseName}${n}.csv`);
//             });
//         });
//     });
// }

// // ---------------------- MATCH AI BUTTONS TO DOM BUTTONS ----------------------
// function matchAIButtons(aiButtons, domElements) {
//     return aiButtons.map(ai => {
//         const found = domElements.find(dom => {
//             const textMatch = dom.name.toLowerCase().includes(ai.text.toLowerCase());
//             const closeX = Math.abs(dom.x - ai.x) < 60;
//             const closeY = Math.abs(dom.y - ai.y) < 60;
//             return textMatch || (closeX && closeY);
//         });

//         return {
//             name: ai.text,
//             href: found ? found.href : "",
//             type: "button",
//             ai_x: ai.x,
//             ai_y: ai.y,
//             dom_x: found ? found.x : "",
//             dom_y: found ? found.y : "",
//             width: found ? found.width : "",
//             height: found ? found.height : ""
//         };
//     });
// }

// // ---------------------- SCAN BUTTON ----------------------
// document.getElementById("scan").onclick = async () => {
//     const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
//     currentTabUrl = tab.url;

//     document.getElementById("downloadCsv").style.display = "none";

//     chrome.tabs.captureVisibleTab(null, { format: "png" }, async (imageBase64) => {

//         // ---- AI DETECTION ----
//         const aiRes = await fetch("http://127.0.0.1:5000/analyze", {
//             method: "POST",
//             headers: { "Content-Type": "application/json" },
//             body: JSON.stringify({ image: imageBase64 })
//         });

//         const aiData = await aiRes.json();
//         const aiButtons = aiData.buttons || [];

//         // ---- FULL-PAGE DOM EXTRACTION ----
//         const domElements = await getAllDOMElements(tab.id);

//         const domButtons = domElements.filter(e => e.type === "button");
//         const domLinks = domElements.filter(e => e.type === "link");

//         // ---- MATCHING ----
//         detectedButtons = matchAIButtons(aiButtons, domButtons);

//         // ---- LINKS ----
//         detectedLinks = domLinks.map(l => ({
//             name: l.name,
//             href: l.href,
//             type: "link",
//             ai_x: "",
//             ai_y: "",
//             dom_x: l.x,
//             dom_y: l.y,
//             width: l.width,
//             height: l.height
//         }));

//         // OUTPUT JSON
//         document.getElementById("output").textContent = JSON.stringify(
//             { buttons: detectedButtons, links: detectedLinks },
//             null, 2
//         );

//         document.getElementById("downloadCsv").style.display = "block";
//     });
// };

// // ---------------------- DOWNLOAD CSV ----------------------
// document.getElementById("downloadCsv").onclick = async () => {

//     const headers = [
//         "name", "href", "type",
//         "ai_x", "ai_y",
//         "dom_x", "dom_y",
//         "width", "height"
//     ];

//     let csv = headers.join(",") + "\n";

//     [...detectedButtons, ...detectedLinks].forEach(item => {
//         csv += [
//             `"${item.name}"`,
//             item.href,
//             item.type,
//             item.ai_x,
//             item.ai_y,
//             item.dom_x,
//             item.dom_y,
//             item.width,
//             item.height
//         ].join(",") + "\n";
//     });

//     const blob = new Blob([csv], { type: "text/csv" });
//     const url = URL.createObjectURL(blob);

//     const baseName = new URL(currentTabUrl).hostname.split(".")[0];
//     const finalFileName = await getNextFileName(baseName);

//     chrome.downloads.download({
//         url,
//         filename: finalFileName,
//         saveAs: false
//     });
// };
