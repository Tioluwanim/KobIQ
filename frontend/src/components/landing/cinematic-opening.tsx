                  <div className="flex items-center gap-3">
                    <Image src={logoWordmark} alt="KobIQ" width={126} height={42} className="h-7 w-auto object-contain" />
                    <span className="hidden h-6 w-px bg-[#e2e5ef] sm:block" />
                    <div className="hidden sm:block">
                      <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-[#7a8296]">Student workspace</p>
                      <p className="text-xs font-extrabold text-[#10172a]">Your money overview</p>
                    </div>
                  </div>
                  <span className="rounded-full border border-[#e2e5ef] bg-white px-3 py-1.5 text-[10px] font-extrabold uppercase tracking-wide text-[#667085]">
                    Sample view
                  </span>
                </div>

                <div className="mt-5 rounded-2xl bg-[#10172a] p-5 text-white sm:p-6">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="text-xs font-semibold text-[#bec6dc]">Reported balance</p>
                      <p className="font-heading mt-2 text-3xl font-extrabold tracking-tight sm:text-4xl">₦28,500</p>
                      <p className="mt-2 text-[11px] font-medium text-[#83e2d1]">Entered by you · Not a live bank balance</p>
                    </div>
                    <span className="grid size-11 place-items-center rounded-xl bg-white/10 text-[#83e2d1]">
                      <Wallet className="size-5" />
                    </span>
                  </div>
                  <div className="mt-5 grid grid-cols-2 gap-3 border-t border-white/10 pt-4">
                    <div>
                      <p className="text-[10px] font-semibold text-[#bec6dc]">Upcoming commitments</p>
                      <p className="mt-1 text-lg font-extrabold">₦12,000</p>
                    </div>
                    <div>
                      <p className="text-[10px] font-semibold text-[#bec6dc]">Your minimum buffer</p>
                      <p className="mt-1 text-lg font-extrabold text-[#83e2d1]">₦5,000</p>
                    </div>
                  </div>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-3">
                  <div className="rounded-2xl border border-[#e2e5ef] bg-white p-4">
                    <div className="flex items-center gap-2 text-[#667085]">
                      <CalendarClock className="size-4" />
                      <span className="text-[10px] font-bold uppercase tracking-wide">Next commitment</span>
                    </div>
                    <p className="mt-3 text-lg font-extrabold">₦3,500</p>
                    <p className="mt-1 text-[11px] text-[#667085]">Transport · Friday</p>
                  </div>
                  <div className="rounded-2xl border border-[#e2e5ef] bg-white p-4">
                    <div className="flex items-center gap-2 text-[#667085]">
                      <TrendingUp className="size-4" />
                      <span className="text-[10px] font-bold uppercase tracking-wide">Savings progress</span>
                    </div>
                    <p className="mt-3 text-lg font-extrabold">40%</p>
                    <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#edf0ff]">
                      <div className="h-full w-[40%] rounded-full bg-[#087568]" />
                    </div>
                  </div>
                </div>

                <div className="mt-4 rounded-2xl border border-[#e2e5ef] bg-white p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <span className="grid size-9 place-items-center rounded-xl bg-[#edf0ff] text-[#4955c2]">
                        <Receipt className="size-4" />
                      </span>
                      <div>
                        <p className="text-xs font-extrabold">Recent activity</p>
                        <p className="text-[10px] text-[#7a8296]">A simple view of your records</p>
                      </div>
                    </div>
                    <span className="text-[10px] font-bold text-[#4955c2]">EXAMPLE</span>
                  </div>
                  <div className="mt-3 space-y-3">
                    <div className="flex items-center justify-between gap-3 text-xs">
                      <span className="text-[#515a70]">Campus transport</span>
                      <span className="font-extrabold text-[#10172a]">−₦1,200</span>
                    </div>
                    <div className="flex items-center justify-between gap-3 text-xs">
                      <span className="text-[#515a70]">Data bundle</span>
                      <span className="font-extrabold text-[#10172a]">−₦2,500</span>
                    </div>
                    <div className="flex items-center justify-between gap-3 text-xs">
                      <span className="flex items-center gap-1.5 text-[#515a70]">
                        <span className="size-1.5 rounded-full bg-[#087568]" /> Savings contribution
                      </span>
                      <span className="font-extrabold text-[#087568]">+₦5,000</span>
                    </div>
                  </div>
                </div>
              </div>
              <figcaption className="px-2 pb-1 pt-4 text-center text-xs leading-relaxed text-[#bec6dc]">
                An illustrative workspace. Your figures come from your own records or a bank connection you choose to enable.
              </figcaption>
            </figure>

            <div className="mt-4 flex items-center justify-center gap-2 text-center text-xs text-[#bec6dc]">
              <span className="size-1.5 rounded-full bg-[#83e2d1]" />
              KobIQ is not a bank and does not hold customer deposits.
            </div>
          </motion.div>
        </div>
      </section>
    </MotionConfig>
  );
}
