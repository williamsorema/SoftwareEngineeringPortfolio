import './Tabs.css';

interface TabOption {
  label: string;
}

interface TabsProps {
  tabs: TabOption[];
  activeTab: number;
  onTabChange: (index: number) => void;
}

function Tabs({ tabs, activeTab, onTabChange }: TabsProps) {
  return (
    <div className="custom-tabs">
      {tabs.map((tab, index) => (
        <button
          key={index}
          className={`custom-tab ${index === activeTab ? 'active' : ''}`}
          onClick={() => onTabChange(index)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}

export default Tabs; 