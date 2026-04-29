import './BackendStatusCheck.css';
import '../../styles/base.css';
import { useState, useEffect } from 'react';
import axios from 'axios';
import {
    ADSAvatar,
    ADSChip,
    ADSIconButton,
    ADSIcon,
    ADSButton,
    ADSListItem,
} from '@sscatlas/atlas-design-system-react';

interface ApiResponse {
    message: string;
}

function BackendStatusCheck() {
    const [online, setOnline] = useState<boolean>(false);

    useEffect(() => {
        const checkBackend = async (): Promise<void> => {
            try {
                const response = await axios.get<ApiResponse>('/api/hello', {
                    timeout: 3000,
                });
                setOnline(!!response.data.message);
            } catch {
                setOnline(false);
            }
        };

        checkBackend();
        const interval = setInterval(checkBackend, 10000); // refresh every 10 seconds
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="status-button">
            <ADSButton disabled>
                <span
                    className={`status-dot ${online ? 'online-dot' : 'offline-dot'}`}
                />
                {online ? 'Online' : 'Offline'}
            </ADSButton>
        </div>  
    );
}

export default BackendStatusCheck;
