import React from "react";

interface Props {
  children: React.ReactNode;
  fallbackTitle?: string;
}

interface State {
  hasError: boolean;
}

export class CanvasErrorBoundary extends React.Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="h-full min-h-[260px] flex flex-col items-center justify-center p-6 text-center text-xs text-slate-400 bg-slate-950/80">
          <div className="font-semibold text-slate-200 mb-1">
            {this.props.fallbackTitle || "3D WebGL View Unavailable"}
          </div>
          <p className="max-w-md">
            WebGL rendering could not be initialized in this browser context. Tabular scientific
            parameters and charts remain fully accessible below.
          </p>
        </div>
      );
    }
    return this.props.children;
  }
}
