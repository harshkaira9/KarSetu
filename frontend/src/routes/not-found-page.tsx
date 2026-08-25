import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="grid min-h-screen place-items-center p-4 text-center">
      <div>
        <p className="text-3xl font-semibold">404</p>
        <p className="mt-2 text-muted-foreground">That page doesn’t exist.</p>
        <Link to="/" className="mt-4 inline-block text-primary hover:underline">
          Back to Practice Cockpit
        </Link>
      </div>
    </div>
  );
}
