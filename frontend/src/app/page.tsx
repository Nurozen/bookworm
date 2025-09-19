"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { BookOpen, Download, Loader2, CheckCircle, AlertCircle } from "lucide-react";

interface BookStatus {
  status: "pending" | "writing" | "completed" | "failed";
  progress: number;
  current_chapter: number;
  total_chapters: number;
  message: string;
  book_id?: string;
}

export default function Home() {
  const [synopsis, setSynopsis] = useState("");
  const [pageCount, setPageCount] = useState(250);
  const [apiKey, setApiKey] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [bookStatus, setBookStatus] = useState<BookStatus | null>(null);
  const [error, setError] = useState("");

  const handleGenerateBook = async () => {
    if (!synopsis.trim()) {
      setError("Please provide a book synopsis");
      return;
    }

    setError("");
    setIsGenerating(true);
    setBookStatus(null);

    try {
      // Prepare request payload
      const payload: { synopsis: string; page_count: number; api_key?: string } = {
        synopsis: synopsis.trim(),
        page_count: pageCount,
      };

      // Only include API key if provided
      if (apiKey.trim()) {
        payload.api_key = apiKey.trim();
      }

      // Start book generation
      const response = await fetch("http://localhost:8000/api/books/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        throw new Error("Failed to start book generation");
      }

      const result = await response.json();
      const bookId = result.book_id;

      // Poll for status updates
      const pollStatus = async () => {
        try {
          const statusResponse = await fetch(`http://localhost:8000/api/books/${bookId}/status`);
          if (!statusResponse.ok) {
            throw new Error("Failed to get status");
          }

          const status = await statusResponse.json();
          setBookStatus(status);

          if (status.status === "completed" || status.status === "failed") {
            setIsGenerating(false);
            return;
          }

          // Continue polling if still in progress
          setTimeout(pollStatus, 2000);
        } catch (_err) {
          setError("Failed to check book status");
          setIsGenerating(false);
        }
      };

      pollStatus();
    } catch (_err) {
      setError("Failed to start book generation. Make sure the backend is running.");
      setIsGenerating(false);
    }
  };

  const handleDownloadBook = async () => {
    if (!bookStatus?.book_id) return;

    try {
      const response = await fetch(`http://localhost:8000/api/books/${bookStatus.book_id}/download`);
      if (!response.ok) {
        throw new Error("Failed to download book");
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `generated_book_${bookStatus.book_id.slice(0, 8)}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (_err) {
      setError("Failed to download book");
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
      <div className="container mx-auto px-4 py-8">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center mb-4">
            <BookOpen className="h-12 w-12 text-indigo-600 mr-3" />
            <h1 className="text-4xl font-bold text-gray-900 dark:text-white">
              Bookworm Agents
            </h1>
          </div>
          <p className="text-xl text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
            Generate complete novels using AI agents. Enter your book synopsis, desired length,
            and API key to create a professionally structured book.
          </p>
        </div>

        <div className="max-w-4xl mx-auto">
          <Card className="mb-6">
            <CardHeader>
              <CardTitle>Book Generation</CardTitle>
              <CardDescription>
                Configure your book parameters and generate a complete novel using AI agents.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div>
                <label htmlFor="synopsis" className="block text-sm font-medium mb-2">
                  Book Synopsis *
                </label>
                <Textarea
                  id="synopsis"
                  placeholder="Enter your book synopsis or back cover description..."
                  value={synopsis}
                  onChange={(e) => setSynopsis(e.target.value)}
                  rows={6}
                  className="resize-none"
                />
                <p className="text-sm text-gray-500 mt-1">
                  Describe your book&apos;s plot, characters, and genre. This will guide the AI agents in creating your story.
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="pageCount" className="block text-sm font-medium mb-2">
                    Target Page Count
                  </label>
                  <Input
                    id="pageCount"
                    type="number"
                    min="50"
                    max="500"
                    value={pageCount}
                    onChange={(e) => setPageCount(parseInt(e.target.value) || 250)}
                  />
                  <p className="text-sm text-gray-500 mt-1">
                    Approximate number of pages (50-500)
                  </p>
                </div>

                <div>
                  <label htmlFor="apiKey" className="block text-sm font-medium mb-2">
                    Google Gemini API Key
                    <span className="text-sm text-gray-500 font-normal"> (optional if set in .env)</span>
                  </label>
                  <Input
                    id="apiKey"
                    type="password"
                    placeholder="Enter your API key..."
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                  />
                  <p className="text-sm text-gray-500 mt-1">
                    Get your key from{" "}
                    <a
                      href="https://makersuite.google.com/app/apikey"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-indigo-600 hover:underline"
                    >
                      Google AI Studio
                    </a>
                    <br />
                    Uses Gemini 1.5 Flash model by default
                  </p>
                </div>
              </div>

              {error && (
                <Alert variant="destructive">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              )}

              <Button
                onClick={handleGenerateBook}
                disabled={isGenerating || !synopsis.trim()}
                className="w-full md:w-auto"
                size="lg"
              >
                {isGenerating ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Generating Book...
                  </>
                ) : (
                  <>
                    <BookOpen className="mr-2 h-4 w-4" />
                    Generate Book
                  </>
                )}
              </Button>
            </CardContent>
          </Card>

          {(bookStatus || isGenerating) && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center">
                  {bookStatus?.status === "completed" && (
                    <CheckCircle className="h-5 w-5 text-green-600 mr-2" />
                  )}
                  {bookStatus?.status === "failed" && (
                    <AlertCircle className="h-5 w-5 text-red-600 mr-2" />
                  )}
                  {(bookStatus?.status === "writing" || isGenerating) && (
                    <Loader2 className="h-5 w-5 text-blue-600 mr-2 animate-spin" />
                  )}
                  Generation Status
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {bookStatus && (
                  <>
                    <div>
                      <div className="flex justify-between text-sm mb-2">
                        <span>Progress</span>
                        <span>{Math.round(bookStatus.progress)}%</span>
                      </div>
                      <Progress value={bookStatus.progress} className="w-full" />
                    </div>

                    <div className="text-sm text-gray-600 dark:text-gray-400">
                      {bookStatus.message}
                      {bookStatus.total_chapters > 0 && (
                        <span className="ml-2">
                          (Chapter {bookStatus.current_chapter} of {bookStatus.total_chapters})
                        </span>
                      )}
                    </div>

                    {bookStatus.status === "completed" && (
                      <Button onClick={handleDownloadBook} className="w-full" size="lg">
                        <Download className="mr-2 h-4 w-4" />
                        Download PDF
                      </Button>
                    )}
                  </>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
