import './ChatUserBubble.css';

interface UserBubbleProp {
    body: String;
    attachedFile?: {
        fileName: string;
        fileSize: number;
        contentType: string;
    };
}

function ChatUserBubble({ body, attachedFile }: UserBubbleProp) {
    const formatFileSize = (bytes: number) => {
        if (bytes < 1024) return bytes + ' B';
        else if (bytes < 1048576) return Math.round(bytes / 1024) + ' KB';
        else return Math.round(bytes / 1048576) + ' MB';
    };

    return (
        <>
            <div className="chat-user-bubble">
                <p className="body-small">{body}</p>
            </div>

            {attachedFile && (
                <div className="file-user-bubble">
                    <div className="chat-attached-file">
                        <div className="chat-attached-file-wrapper">
                            <span className="material-symbols-outlined material-file">
                                description
                            </span>
                            <div className="file-info">
                                <p className="file-name">
                                    {attachedFile.fileName}
                                </p>
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
}

export default ChatUserBubble;
