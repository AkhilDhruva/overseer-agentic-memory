/-
T4_Injectivity.lean — machine-checked proof of the non-cryptographic fragment of T4:
the canonical serialization of a CONCEPT normal form is INJECTIVE.

Model (bridged to CPython by verification/lean/bridge_check.py):
  * a string is a list of Unicode codepoints (List Nat);
  * `escChar` mirrors CPython json.dumps with ensure_ascii=False: short escapes for
    " \ \b \t \n \f \r, `\u00xy` (lowercase hex) for the remaining C0 controls,
    every other codepoint passes through literally;
  * `encode label leaves` mirrors, codepoint for codepoint,
      json.dumps({"schema":"TKG-Spine-v2","kind":"concept","label":label,
                  "leaves":leaves}, sort_keys=True, separators=(",",":"),
                 ensure_ascii=False)
    i.e.  {"kind":"concept","label":JSTR(label),"leaves":[JSTR(l1),...],"schema":"TKG-Spine-v2"}
    (sort_keys order: kind < label < leaves < schema).

THEOREM (encode_injective): encode l1 L1 = encode l2 L2 -> l1 = l2 AND L1 = L2.

Together with the injectivity of UTF-8 on Unicode scalar sequences (standard) and
SHA-256 collision-resistance (the explicitly stated, unremoved assumption), this
discharges by machine check the serialization-injectivity fragment that Z3 (D2,
check4) could not certify without induction. The engine feeds `leaves` as a
sorted, de-duplicated list, so list equality here is set equality there.

Checked with Lean 4 core only (no mathlib).  Run:  lean T4_Injectivity.lean
-/

abbrev Str := List Nat  -- Unicode codepoints

/-- lowercase hex digit codepoint for n < 16 ('0'..'9','a'..'f') -/
def hexDig (n : Nat) : Nat := if n < 10 then 48 + n else 87 + n

theorem hexDig_inj {m n : Nat} (hm : m < 16) (hn : n < 16)
    (h : hexDig m = hexDig n) : m = n := by
  unfold hexDig at h
  split at h <;> split at h <;> omega

/-- short-escape table: codepoint after the backslash, if c has a short escape.
    34=" 92=\ 8=\b 9=\t 10=\n 12=\f 13=\r ; outputs: 34 92 98 116 110 102 114 -/
def short : Nat → Option Nat
  | 34 => some 34
  | 92 => some 92
  | 8  => some 98
  | 9  => some 116
  | 10 => some 110
  | 12 => some 102
  | 13 => some 114
  | _  => none

theorem short_inj {c₁ c₂ d : Nat} (h₁ : short c₁ = some d)
    (h₂ : short c₂ = some d) : c₁ = c₂ := by
  unfold short at h₁ h₂
  split at h₁ <;> split at h₂ <;> simp_all <;> omega

theorem short_ne_u {c d : Nat} (h : short c = some d) : d ≠ 117 := by
  unfold short at h
  split at h <;> simp_all <;> omega

theorem short_34 : short 34 = some 34 := rfl
theorem short_92 : short 92 = some 92 := rfl

/-- ctrl chars with a short escape never reach the \u00xy branch;
    conversely the literal branch never emits 34 or 92. -/
theorem short_none_ne34 {c : Nat} (h : short c = none) : c ≠ 34 := by
  intro e; subst e; simp [short] at h

theorem short_none_ne92 {c : Nat} (h : short c = none) : c ≠ 92 := by
  intro e; subst e; simp [short] at h

/-- one escaped chunk, exactly as CPython emits it -/
def escChar (c : Nat) : List Nat :=
  match short c with
  | some d => [92, d]
  | none   =>
      if c < 32 then [92, 117, 48, 48, hexDig (c / 16), hexDig (c % 16)]
      else [c]

def esc : Str → List Nat
  | []     => []
  | c :: s => escChar c ++ esc s

/-- KEY LEMMA (prefix-determinism): the escaped body plus an unescaped closing
    quote parses uniquely — no decoder needed, one structural induction. -/
theorem escTail : ∀ (a b : Str) (x y : List Nat),
    esc a ++ 34 :: x = esc b ++ 34 :: y → a = b ∧ x = y := by
  intro a
  induction a with
  | nil =>
    intro b x y H
    cases b with
    | nil => simp [esc] at H; exact ⟨rfl, H⟩
    | cons d b' =>
      exfalso
      cases hd : short d with
      | some e => simp [esc, escChar, hd] at H
      | none =>
        by_cases h32 : d < 32
        · simp [esc, escChar, hd, h32] at H
        · simp [esc, escChar, hd, h32] at H
          exact short_none_ne34 hd H.1.symm
  | cons c a' ih =>
    intro b x y H
    cases b with
    | nil =>
      exfalso
      cases hc : short c with
      | some e => simp [esc, escChar, hc] at H
      | none =>
        by_cases h32 : c < 32
        · simp [esc, escChar, hc, h32] at H
        · simp [esc, escChar, hc, h32] at H
          exact short_none_ne34 hc H.1
    | cons d b' =>
      cases hc : short c with
      | some e =>
        cases hd : short d with
        | some f =>
          -- [92,e] vs [92,f]
          simp [esc, escChar, hc, hd] at H
          obtain ⟨hef, Ht⟩ := H
          obtain ⟨ha, hx⟩ := ih b' x y Ht
          subst hef
          exact ⟨by rw [short_inj hc hd, ha], hx⟩
        | none =>
          by_cases h32 : d < 32
          · -- [92,e] vs [92,117,...] : e = 117 contradicts short_ne_u
            exfalso
            simp [esc, escChar, hc, hd, h32] at H
            exact short_ne_u hc H.1
          · -- [92,e] vs [d] literal: d = 92 contradicts short d = none
            exfalso
            simp [esc, escChar, hc, hd, h32] at H
            exact short_none_ne92 hd H.1.symm
      | none =>
        by_cases h32 : c < 32
        · cases hd : short d with
          | some f =>
            exfalso
            simp [esc, escChar, hc, hd, h32] at H
            exact short_ne_u hd H.1.symm
          | none =>
            by_cases h32d : d < 32
            · -- \u00xy vs \u00xy
              simp [esc, escChar, hc, hd, h32, h32d] at H
              obtain ⟨hh1, hh2, Ht⟩ := H
              have e1 : c / 16 = d / 16 :=
                hexDig_inj (by omega) (by omega) hh1
              have e2 : c % 16 = d % 16 :=
                hexDig_inj (Nat.mod_lt _ (by omega)) (Nat.mod_lt _ (by omega)) hh2
              have : c = d := by omega
              obtain ⟨ha, hx⟩ := ih b' x y Ht
              exact ⟨by rw [this, ha], hx⟩
            · -- \u00xy vs literal d : d = 92 contradiction
              exfalso
              simp [esc, escChar, hc, hd, h32, h32d] at H
              exact short_none_ne92 hd H.1.symm
        · cases hd : short d with
          | some f =>
            exfalso
            simp [esc, escChar, hc, hd, h32] at H
            exact short_none_ne92 hc H.1
          | none =>
            by_cases h32d : d < 32
            · exfalso
              simp [esc, escChar, hc, hd, h32, h32d] at H
              exact short_none_ne92 hc H.1
            · -- literal vs literal
              simp [esc, escChar, hc, hd, h32, h32d] at H
              obtain ⟨hcd, Ht⟩ := H
              obtain ⟨ha, hx⟩ := ih b' x y Ht
              exact ⟨by rw [hcd, ha], hx⟩

/-- JSON string literal: quote, escaped body, quote (34 = '"') -/
def jstr (s : Str) : List Nat := 34 :: (esc s ++ [34])

theorem jstrTail {s t : Str} {u v : List Nat}
    (h : jstr s ++ u = jstr t ++ v) : s = t ∧ u = v := by
  simp only [jstr, List.cons_append, List.append_assoc, List.cons.injEq] at h
  exact escTail s t u v h.2

/-- comma-joined array items: [JSTR(s1),JSTR(s2),...]  (44 = ',') -/
def items : List Str → List Nat
  | []          => []
  | [s]         => jstr s
  | s :: s' :: ss => jstr s ++ 44 :: items (s' :: ss)

/-- array body plus the unconsumed closing bracket parses uniquely (93 = ']') -/
theorem itemsTail : ∀ (L M : List Str) (x y : List Nat),
    items L ++ 93 :: x = items M ++ 93 :: y → L = M ∧ x = y := by
  intro L
  induction L with
  | nil =>
    intro M x y H
    cases M with
    | nil => simp [items] at H; exact ⟨rfl, H⟩
    | cons t ts =>
      exfalso
      cases ts with
      | nil => simp [items, jstr] at H
      | cons t' ts' => simp [items, jstr] at H
  | cons s ss ih =>
    intro M x y H
    cases M with
    | nil =>
      exfalso
      cases ss with
      | nil => simp [items, jstr] at H
      | cons s' ss' => simp [items, jstr] at H
    | cons t ts =>
      cases ss with
      | nil =>
        cases ts with
        | nil =>
          -- [s] vs [t]
          simp only [items] at H
          obtain ⟨hst, htail⟩ := jstrTail H
          simp at htail
          exact ⟨by rw [hst], htail⟩
        | cons t' ts' =>
          -- [s] vs t :: t' :: ts' : after jstr, 93 vs 44
          exfalso
          simp only [items, List.append_assoc] at H
          obtain ⟨_, htail⟩ := jstrTail H
          simp at htail
      | cons s' ss' =>
        cases ts with
        | nil =>
          exfalso
          simp only [items, List.append_assoc] at H
          obtain ⟨_, htail⟩ := jstrTail H
          simp at htail
        | cons t' ts' =>
          simp only [items, List.append_assoc] at H
          obtain ⟨hst, htail⟩ := jstrTail H
          simp only [List.cons_append, List.cons.injEq] at htail
          obtain ⟨hLM, hxy⟩ := ih (t' :: ts') x y htail.2
          exact ⟨by rw [hst, hLM], hxy⟩

/-- fixed literal pieces of the sorted-keys object layout -/
def S (s : String) : List Nat := s.toList.map (fun ch => ch.toNat)

def PRE : List Nat := S "{\"kind\":\"concept\",\"label\":"
def MID : List Nat := S ",\"leaves\":["
def SUFTAIL : List Nat := S ",\"schema\":\"TKG-Spine-v2\"}"

/-- the concept normal form's canonical serialization, at codepoint level -/
def encode (label : Str) (leaves : List Str) : List Nat :=
  PRE ++ (jstr label ++ (MID ++ (items leaves ++ (93 :: SUFTAIL))))

theorem app_cancel {α} : ∀ (p a b : List α), p ++ a = p ++ b → a = b := by
  intro p
  induction p with
  | nil => intro a b h; simpa using h
  | cons hd tl ih => intro a b h; simp only [List.cons_append, List.cons.injEq] at h; exact ih a b h.2

/-- MAIN THEOREM: the canonical concept serialization is injective. -/
theorem encode_injective (l₁ l₂ : Str) (L₁ L₂ : List Str)
    (h : encode l₁ L₁ = encode l₂ L₂) : l₁ = l₂ ∧ L₁ = L₂ := by
  unfold encode at h
  have h1 := app_cancel PRE _ _ h
  obtain ⟨hl, h2⟩ := jstrTail h1
  have h3 := app_cancel MID _ _ h2
  obtain ⟨hL, _⟩ := itemsTail L₁ L₂ SUFTAIL SUFTAIL h3
  exact ⟨hl, hL⟩

/-- corollary in the form the paper states T4's non-crypto fragment:
    distinct normal forms yield distinct preimages. -/
theorem encode_distinguishes (l₁ l₂ : Str) (L₁ L₂ : List Str)
    (hne : l₁ ≠ l₂ ∨ L₁ ≠ L₂) : encode l₁ L₁ ≠ encode l₂ L₂ := by
  intro h
  obtain ⟨hl, hL⟩ := encode_injective l₁ l₂ L₁ L₂ h
  cases hne with
  | inl hne => exact hne hl
  | inr hne => exact hne hL

-- ---------------------------------------------------------------------------
-- Bridge vectors (printed; bridge_check.py compares against the Python model
-- AND CPython json.dumps on the same inputs)
-- ---------------------------------------------------------------------------
def v1 : List Nat := encode (S "physics") [S "aa", S "bb"]
def v2 : List Nat := encode (S "he said \"hi\"\\") [S "e5"]
def v3 : List Nat := encode ([31, 9, 10, 8, 12, 13, 0]) []          -- C0 controls
def v4 : List Nat := encode (S "üñî😀") [[128169], [20320, 22909]]  -- unicode
def v5 : List Nat := encode [] [[]]                                  -- empties

#eval IO.println (String.intercalate "," (v1.map toString))
#eval IO.println (String.intercalate "," (v2.map toString))
#eval IO.println (String.intercalate "," (v3.map toString))
#eval IO.println (String.intercalate "," (v4.map toString))
#eval IO.println (String.intercalate "," (v5.map toString))
