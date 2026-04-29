import './ChatPage.css';
import Navrail from './components/Navrail/Navrail';
import Chat from './components/Chat/Chat';

function ChatPage() {

    const isMobile = window.innerWidth <= 768; // Check if the device is mobile

    return (
        <main id="app">
            {/* Render Navrail on larger screens only */}
            {   !isMobile && (
                <div className="app-left">
                    <Navrail />
                </div>
            )}

            <div className="app-right">
                <Chat />
            </div>

            {/* Render Navrail on mobile screens */}
            {   isMobile && (
                <div className="app-left">
                    <Navrail />
                </div>
            )}
        </main>
    );
}

export default ChatPage;
