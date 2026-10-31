// Shown at sign-up and upload (T16): where PDFs go and how long they stay.
export default function Notice() {
  return (
    <p className="message message-info">
      <span aria-hidden="true">ⓘ</span>
      <span>
        PDFs are sent to Groq, a third-party AI service on a free plan, to write the questions. Don't
        upload anything private. Your PDFs, quizzes and results are deleted 7 days after upload.
      </span>
    </p>
  );
}
