import { useEffect, useRef, useState } from 'react';

interface TypewriterTextProps {
  text: string;
  speed?: number;
}

const TypewriterText: React.FC<TypewriterTextProps> = ({ text, speed = 10 }) => {
  const [displayedText, setDisplayedText] = useState('');
  const timeoutRef = useRef<number | null>(null);
  const indexRef = useRef(0); // 🔑 Fix: stable index

  useEffect(() => {
    const cleanText = text.replace(/\s*\n\s*/g, ' ');
    setDisplayedText('');
    indexRef.current = 0; // Reset index on new text

    const type = () => {
      if (indexRef.current < cleanText.length) {
        setDisplayedText((prev) => prev + cleanText.charAt(indexRef.current));
        indexRef.current += 1;
        timeoutRef.current = window.setTimeout(type, speed);
      }
    };

    type(); // Start typing

    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, [text, speed]);

  return <p className="bubble-1-text">{displayedText}</p>;
};

export default TypewriterText;
