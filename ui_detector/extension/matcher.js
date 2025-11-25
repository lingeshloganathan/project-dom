function matchAIButtons(aiButtons, domButtons) {
    return aiButtons.map(ai => {
        const found = domButtons.find(dom => {
            const textMatch = dom.text.toLowerCase().includes(ai.text.toLowerCase());
            const closeX = Math.abs(dom.x - ai.x) < 60;
            const closeY = Math.abs(dom.y - ai.y) < 60;

            return textMatch || (closeX && closeY);
        });

        return {
            text: ai.text,
            ai_position: { x: ai.x, y: ai.y },
            dom_position: found ? { x: found.x, y: found.y } : null,
            width: found ? found.width : null,
            height: found ? found.height : null
        };
    });
}
