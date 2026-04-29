import './ChatAskPolarisAvatar.css'

import { ADSIconButton } from '@sscatlas/atlas-design-system-react';

import userAvatar from "../../../../../../../assets/images/navrail/polaris-logo-home.svg"

function ChatUserAvatar() {
    return (
        <div className="chat-askpolaris-avatar">
            <ADSIconButton disabled={true}><img src={userAvatar} className="chat-askpolaris-avatar-icon" alt="User Avatar"/></ADSIconButton>
            <p className="chat-askpolaris-avatar-text title-small">Polaris</p>
        </div>
    );
}

export default ChatUserAvatar;