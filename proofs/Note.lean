section Note

variable {α : Type} (size : α → Nat) (budget : Nat)

def fill : Nat → List α → List α
  | _, [] => []
  | used, x :: xs => if used + size x ≤ budget then x :: fill (used + size x) xs else fill used xs

def total (xs : List α) : Nat := (xs.map size).sum

theorem never_over_budget (xs : List α) : ∀ used, used ≤ budget → used + total size (fill size budget used xs) ≤ budget := by
  induction xs with
  | nil => intro used h; simpa [fill, total] using h
  | cons x xs ih =>
    intro used h
    unfold fill
    split
    · rename_i fits
      have := ih _ fits
      simp only [total, List.map_cons, List.sum_cons] at this ⊢
      omega
    · exact ih used h

theorem nothing_invented (xs : List α) : ∀ used, (fill size budget used xs).Sublist xs := by
  induction xs with
  | nil => intro _; simp [fill]
  | cons x xs ih =>
    intro used
    unfold fill
    split
    · exact (ih _).cons_cons x
    · exact (ih _).cons x

theorem all_back_when_it_fits (xs : List α) : ∀ used, used + total size xs ≤ budget → fill size budget used xs = xs := by
  induction xs with
  | nil => intro _ _; rfl
  | cons x xs ih =>
    intro used h
    simp only [total, List.map_cons, List.sum_cons] at h
    unfold fill
    rw [ite_eq_left (by omega), ih _ (by simp only [total]; omega)]

theorem first_part_decides (xs ys : List α) : ∀ used,
    fill size budget used (xs ++ ys) = fill size budget used xs ++ fill size budget (used + total size (fill size budget used xs)) ys := by
  induction xs with
  | nil => intro used; simp [fill, total]
  | cons x xs ih =>
    intro used
    simp only [List.cons_append, fill]
    split
    · rw [ih]; simp [total, Nat.add_assoc]
    · exact ih used

theorem left_out_only_without_room (xs ys : List α) (x : α) (used : Nat) :
    fill size budget used (xs ++ x :: ys) =
      fill size budget used xs ++
        (if used + total size (fill size budget used xs) + size x ≤ budget
          then x :: fill size budget (used + total size (fill size budget used xs) + size x) ys
          else fill size budget (used + total size (fill size budget used xs)) ys) := by
  rw [first_part_decides]
  congr 1

variable (rule lost : α → Bool) (before : α → α → Bool)

def ordered (xs : List α) : List α :=
  ((xs.filter lost).filter rule).mergeSort before ++ ((xs.filter lost).filter (fun x => !rule x)).mergeSort before

def note (used : Nat) (xs : List α) : List α := fill size budget used (ordered rule lost before xs)

theorem only_lost_messages (xs : List α) (used : Nat) (x : α) (h : x ∈ note size budget rule lost before used xs) :
    x ∈ xs ∧ lost x = true := by
  have := (nothing_invented size budget _ used).subset h
  simp only [ordered, List.mem_append, List.mem_mergeSort, List.mem_filter] at this
  rcases this with h | h <;> exact h.1

theorem silent_when_nothing_is_lost (xs : List α) (used : Nat) (h : ∀ x ∈ xs, lost x = false) :
    note size budget rule lost before used xs = [] := by
  apply List.eq_nil_iff_forall_not_mem.mpr
  intro x hx
  have ⟨a, b⟩ := only_lost_messages size budget rule lost before xs used x hx
  simp [h x a] at b

theorem small_talk_never_costs_a_rule (xs : List α) (used : Nat) :
    (note size budget rule lost before used xs).filter rule =
      note size budget rule lost before used (xs.filter rule) := by
  have sorted_rules : ∀ x ∈ ((xs.filter lost).filter rule).mergeSort before, rule x = true := by
    intro x h; simp only [List.mem_mergeSort, List.mem_filter] at h; exact h.2
  have sorted_talk : ∀ x ∈ ((xs.filter lost).filter (fun x => !rule x)).mergeSort before, rule x = false := by
    intro x h; simp only [List.mem_mergeSort, List.mem_filter] at h; simpa using h.2
  have swap : (xs.filter rule).filter lost = (xs.filter lost).filter rule := by
    simp only [List.filter_filter]; congr 1; funext x; exact Bool.and_comm _ _
  have none : (((xs.filter rule).filter lost).filter (fun x => !rule x)) = [] := by
    rw [swap, List.filter_filter]
    apply List.filter_eq_nil_iff.mpr
    intro x _; cases rule x <;> simp
  unfold note ordered
  rw [first_part_decides, List.filter_append]
  have keep : (fill size budget used (((xs.filter lost).filter rule).mergeSort before)).filter rule =
      fill size budget used (((xs.filter lost).filter rule).mergeSort before) :=
    List.filter_eq_self.mpr fun x h => sorted_rules x ((nothing_invented size budget _ used).subset h)
  have drop : (fill size budget (used + total size (fill size budget used (((xs.filter lost).filter rule).mergeSort before)))
      (((xs.filter lost).filter (fun x => !rule x)).mergeSort before)).filter rule = [] :=
    List.filter_eq_nil_iff.mpr fun x h => by simp [sorted_talk x ((nothing_invented size budget _ _).subset h)]
  rw [keep, drop, none, swap]
  simp

end Note

structure Item where
  rule : Bool
  long : Bool
  message : Nat
  part : Nat
  chars : Nat
  gone : Bool

def Item.before (a b : Item) : Bool :=
  if a.long != b.long then b.long
  else if a.message != b.message then b.message < a.message
  else a.part ≤ b.part

def answer (line : String) : String :=
  match (line.trimAscii.toString.splitOn " ").map String.toNat! with
  | budget :: used :: rest =>
    let rec items : List Nat → List Item
      | r :: l :: m :: p :: c :: g :: more => ⟨r == 1, l == 1, m, p, c, g == 1⟩ :: items more
      | _ => []
    let out := note (fun i => i.chars + 3) budget Item.rule Item.gone Item.before used (items rest)
    " ".intercalate (out.map fun i => s!"{i.message}.{i.part}")
  | _ => ""

def main : IO Unit := do
  let text ← (← IO.getStdin).readToEnd
  for line in text.splitOn "\n" do
    unless line.isEmpty do IO.println (answer line)

#print axioms never_over_budget
#print axioms all_back_when_it_fits
#print axioms left_out_only_without_room
#print axioms only_lost_messages
#print axioms silent_when_nothing_is_lost
#print axioms small_talk_never_costs_a_rule
