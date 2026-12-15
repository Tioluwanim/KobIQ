"use client";
import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import logo from "../../../public/brand/logo.png";
import { recoverRedirect, registerWithEmail, signInWithGoogle, type Session } from "@/lib/auth/auth-service";

const schema = z.object({
  first_name: z.string().trim().min(2, "Enter your first name."),
  last_name: z.string().trim().min(2, "Enter your last name."),
  email: z.string().trim().email("Enter a valid email address."),
  phone_number: z.string().trim().min(10, "Enter a valid Nigerian or international mobile number."),
  password: z.string().min(10, "Use at least 10 characters.").regex(/(?=.*[A-Za-z])(?=.*\d)/, "Include a letter and a number."),
  confirm: z.string(),
  terms: z.boolean().refine(Boolean, "Accept the terms to continue."),
}).refine(v => v.password === v.confirm, { path: ["confirm"], message: "Passwords don’t match." });
type Values = z.infer<typeof schema>;

export default function Register() {
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const { register, handleSubmit, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { terms: false } });

  async function run(task: () => Promise<Session | null>) {
    setBusy(true); setMessage("");
    try {
      const s = await task();
      if (s) location.assign("/onboarding");
    } catch (e) { setMessage((e as Error).message); }
    finally { setBusy(false); }
  }
  useEffect(() => { void run(recoverRedirect); }, []);

  const field = (key: "first_name" | "last_name" | "email" | "phone_number" | "password" | "confirm", label: string, type: string, auto: string) => (
    <label className="block text-sm font-bold">{label}
      <input {...register(key)} type={type} autoComplete={auto} aria-invalid={!!errors[key]} className="field mt-1 font-normal" />
      {errors[key] && <span role="alert" className="mt-1 block font-normal text-red-700">{errors[key]?.message}</span>}
    </label>
  );
  return (
    <main className="min-h-screen bg-mist px-5 py-10">
      <div className="mx-auto max-w-md rounded-3xl bg-white p-6 sm:p-8">
        <Link href="/"><Image src={logo} alt="KobIQ home" className="h-9 w-auto" /></Link>
        <h1 className="mt-6 text-3xl font-extrabold">Create your KobIQ account.</h1>
        <p className="mt-2 text-ink">Use any email address. A university email isn’t needed.</p>
        <form noValidate className="mt-6 space-y-4" onSubmit={handleSubmit(async v => {
          setBusy(true);
          setMessage("");
          try {
            const result = await registerWithEmail(v);
            setMessage(`${result.message} Check your email to verify the account.`);
          } catch (e) {
            setMessage((e as Error).message);
          } finally {
            setBusy(false);
          }
        })}>
          <div className="grid gap-3 sm:grid-cols-2">
            {field("first_name", "First name", "text", "given-name")}
            {field("last_name", "Last name", "text", "family-name")}
          </div>
          {field("email", "Email address", "email", "email")}
          {field("phone_number", "Mobile number", "tel", "tel")}
          {field("password", "Password", show ? "text" : "password", "new-password")}
          {field("confirm", "Confirm password", show ? "text" : "password", "new-password")}
          <label className="flex gap-2 text-sm"><input type="checkbox" checked={show} onChange={e => setShow(e.target.checked)} />Show passwords</label>
          <label className="flex gap-2 text-sm"><input type="checkbox" {...register("terms")} /><span>I accept the <a href="/terms" target="_blank" className="underline">Terms</a> and <a href="/privacy" target="_blank" className="underline">Privacy Policy</a>.</span></label>
          {errors.terms && <p role="alert" className="text-sm text-red-700">{errors.terms.message}</p>}
          <button disabled={busy} className="btn btn-main w-full disabled:opacity-60">{busy ? "Please wait…" : "Create account"}</button>
        </form>
        <p className="my-5 text-center text-sm text-ink">or continue with</p>
        {/* Add the official Google G asset from Google's branding kit */}
        <button disabled={busy} onClick={() => run(signInWithGoogle)} className="btn btn-alt w-full">Continue with Google</button>
        <p className="mt-4 text-center text-sm"><Link href="/login" className="underline">Already have an account? Sign in</Link></p>
        {message && <p role="status" className="mt-4 rounded-xl bg-mint p-3 text-sm">{message}</p>}
      </div>
    </main>
  );
}
