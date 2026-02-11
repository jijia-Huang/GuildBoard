import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="gb-page">
      <h2 className="gb-page__title">Not found</h2>
      <p className="gb-page__muted">This page does not exist.</p>
      <p>
        <Link to="/board">Go to board</Link>
      </p>
    </div>
  );
}

