import "./chatAskpolarisBubble.css";
import Markdown from 'react-markdown';

interface AskPolarisBubbleProp {
    title: string;
    body: string;
    isStreaming?: boolean;
}

function ChatAskpolarisBubble({ title, body, isStreaming }: AskPolarisBubbleProp) {
    const isThinking = body.trim() === "" || isStreaming;

    return (
        <div className={`chat-askpolaris-bubble bubble-ai ${isThinking ? 'loading' : ''}`}>
            {title && <p className="title-medium">{title}</p>}
            {body.trim() === "" ? (
                <div className="chat-ai-typing-indicator">
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                </div>
            ) : (
                <div className="body-medium">
                    <Markdown>{body}</Markdown>
                </div>
            )}
        </div>
    );
}


export default ChatAskpolarisBubble;
