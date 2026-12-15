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
  phone_number: z.string().trim().min(10, "Enter a valid Nigerian or international mobile number.").regex(/^\+?[0-9\s()-]{10,20}$/, "Use a valid phone number."),
  password: z.string().min(10, "Use at least 10 characters.").regex(/(?=.*[A-Za-z])(?=.*\d)/, "Include a letter and a number."),
  confirm: z.string(),
  terms: z.boolean().refine(Boolean, "Accept the Terms and Privacy Policy to continue."),
}).refine((value) => value.password === value.confirm, {
  path: ["confirm"],
  message: "Passwords don’t match.",
});
type Values = z.infer<typeof schema>;

export default function Register() {
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [registeredEmail, setRegisteredEmail] = useState("");
  const { register, handleSubmit, formState: { errors } } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { terms: false },
  });

  async function run(task: () => Promise<Session | null>) {
    setBusy(true);
    setMessage("");
    try {
      const session = await task();
      if (session) window.location.assign("/onboarding");
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : "Sign-in could not be completed. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    let active = true;
    recoverRedirect()
      .then((session) => {
        if (active && session) window.location.assign("/onboarding");
      })
      .catch((cause) => {
        if (active) setMessage(cause instanceof Error ? cause.message : "Google sign-in could not be completed.");
      });
    return () => { active = false; };
  }, []);

  const field = (
    key: "first_name" | "last_name" | "email" | "phone_number" | "password" | "confirm",
    label: string,
    type: string,
    auto: string,
  ) => (
    <label className="block text-sm font-semibold text-[#10172a]">
      {label}
      <input {...register(key)} type={type} autoComplete={auto} aria-invalid={!!errors[key]} className="field mt-1 font-normal" />
      {errors[key] && <span role="alert" className="mt-1 block text-xs font-normal text-red-700">{errors[key]?.message}</span>}
    </label>
  );

  return (
    <main className="min-h-screen bg-mist px-5 py-10 sm:py-14">
      <section className="mx-auto max-w-xl rounded-3xl border border-[#e2e5ef] bg-white p-6 shadow-sm sm:p-8">
        <Link href="/"><Image src={logo} alt="KobIQ home" className="h-9 w-auto" priority /></Link>
        <p className="mt-7 text-xs font-bold uppercase tracking-[0.18em] text-[#4955c2]">Get started</p>
        <h1 className="mt-2 text-3xl font-extrabold text-[#10172a]">Create your KobIQ account</h1>
        <p className="mt-2 text-sm leading-relaxed text-[#515a70]">Use your preferred email address. A university email is not required.</p>

        {registeredEmail ? (
          <div className="mt-6 rounded-2xl border border-[#b8e8dc] bg-[#effbf7] p-5" role="status" aria-live="polite">
            <h2 className="font-bold text-[#075e52]">Check your inbox to verify your email</h2>
            <p className="mt-2 text-sm text-[#245f58]">We submitted the registration for <strong>{registeredEmail}</strong>. Open the verification email and follow its instructions. Check your spam or promotions folder too.</p>
            <p className="mt-2 text-sm text-[#245f58]">After verification, return here and sign in to continue setting up your account.</p>
            <Link href="/login" className="btn btn-main mt-4 w-full">Go to sign in</Link>
          </div>
        ) : (
          <form noValidate className="mt-6 space-y-4" onSubmit={handleSubmit(async (values) => {
            setBusy(true);
            setMessage("");
            try {
              const { confirm: _confirm, terms: _terms, ...payload } = values;
              await registerWithEmail(payload);
              setRegisteredEmail(values.email.trim());
