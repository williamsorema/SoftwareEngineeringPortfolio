import './ChatAskpolarisFeedbackBubble.css'

import { ADSChip } from '@sscatlas/atlas-design-system-react';

import greenCheck from '../../../../../../../assets/images/chat/bubbles/askpolaris_bubbles/chat_askpolaris_feedback_bubble/green_check.svg'
import redCheck from '../../../../../../../assets/images/chat/bubbles/askpolaris_bubbles/chat_askpolaris_feedback_bubble/red_check.svg'

interface AskPolarisBubbleProp {
    title: string;
}

function ChatAskpolarisBubble( { title }: AskPolarisBubbleProp) {
    return (
        <div className="chat-askpolaris-bubble">
            <p className="title-medium">{title}</p>

            <div className="chat-askpolaris-bubble-feedback">
                <ADSChip><img src={greenCheck}/><p>Yes</p></ADSChip>
                <ADSChip><img src={redCheck}/><p>No</p></ADSChip>
            </div>
        </div>
    );
}

export default ChatAskpolarisBubble;