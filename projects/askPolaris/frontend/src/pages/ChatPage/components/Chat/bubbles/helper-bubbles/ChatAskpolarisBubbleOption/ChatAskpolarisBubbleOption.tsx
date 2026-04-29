import './ChatAskpolarisBubbleOption.css';
import { ADSButton } from '@sscatlas/atlas-design-system-react';
import { useState, useRef } from 'react';

interface ChatAskPolarisBubbleOptionProps {
  body: string;
}

function ChatAskpolarisBubbleOption({ body }: ChatAskPolarisBubbleOptionProps) {
    const [showTooltip, setShowTooltip] = useState(false);
    const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });
    const timeoutRef = useRef<number | null>(null);

    const handleCopy = (e: React.MouseEvent) => {
        navigator.clipboard.writeText(body)
        .then(() => {
            const { clientX, clientY } = e;
            setTooltipPos({ x: clientX, y: clientY });
            setShowTooltip(true);

            // Hide after 0.5 seconds
            if (timeoutRef.current) clearTimeout(timeoutRef.current);
            timeoutRef.current = window.setTimeout(() => {
            setShowTooltip(false);
            }, 500);
        })
        .catch(err => {
            console.error('Failed to copy:', err);
        });
    };

    return (
        <div className="chat-askpolaris-options">
            <div onClick={handleCopy}>
                <ADSButton>
                    <span className="material-symbols-outlined">content_copy</span>
                </ADSButton>
            </div>
        <div>
            <ADSButton>
                <span className="material-symbols-outlined">cached</span>
            </ADSButton>
        </div>

        {showTooltip && (
            <div
            className="copy-tooltip"
            style={{
                position: 'fixed',
                top: tooltipPos.y + 10,
                left: tooltipPos.x + 10,
                backgroundColor: '#333',
                color: '#fff',
                padding: '4px 8px',
                borderRadius: '4px',
                fontSize: '12px',
                zIndex: 9999,
                opacity: 0.9,
                pointerEvents: 'none',
            }}
            >
                Copied!
            </div>
        )}
        </div>
    );
}

export default ChatAskpolarisBubbleOption;
