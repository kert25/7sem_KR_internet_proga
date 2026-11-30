/-!
# Linear search: functional model and correctness lemmas

The file formalises a recursive model of linear search over a list of natural
numbers together with the two halves of its specification:

* if the algorithm returns `some index`, the element at that index equals the
  target value;
* if the algorithm returns `none`, the target value does not occur in the list.
-/
namespace ProofLab

/-- Recursive model of linear search.  The returned index is relative to `values`. -/
def linearSearch (target : Nat) : List Nat → Option Nat
  | [] => none
  | value :: rest =>
      if value = target then some 0 else (linearSearch target rest).map (· + 1)

/-- Soundness: a returned index really points at the searched value. -/
theorem linearSearch_index :
    ∀ (values : List Nat) (index : Nat),
      linearSearch target values = some index → values[index]? = some target
  | [], _, found => by
      simp [linearSearch] at found
  | value :: rest, index, found => by
      rw [linearSearch] at found
      split at found
      · rename_i same
        injection found with indexEq
        subst indexEq
        simp [same]
      · rename_i different
        cases restFound : linearSearch target rest with
        | none => simp [restFound] at found
        | some restIndex =>
            rw [restFound] at found
            simp only [Option.map_some, Option.some.injEq] at found
            subst found
            rw [List.getElem?_cons_succ]
            exact linearSearch_index rest restIndex restFound

/-- Completeness: `none` means the searched value is absent from the list. -/
theorem linearSearch_absent :
    ∀ (values : List Nat), linearSearch target values = none → target ∉ values
  | [], _ => by simp
  | value :: rest, absent => by
      rw [linearSearch] at absent
      split at absent
      · rename_i same
        simp at absent
      · rename_i different
        cases restFound : linearSearch target rest with
        | none =>
            rw [restFound] at absent
            intro member
            rw [List.mem_cons] at member
            cases member with
            | inl isValue => exact different isValue.symm
            | inr inRest => exact linearSearch_absent rest restFound inRest
        | some restIndex =>
            rw [restFound] at absent
            simp at absent

end ProofLab
