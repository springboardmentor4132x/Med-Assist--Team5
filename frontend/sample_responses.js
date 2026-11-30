window.SAMPLE_RESPONSES = {
  "Hypertension, low risk": {
    "input": {
      "assessment_id": "DEMO-001",
      "predicted_condition": "Hypertension",
      "symptoms": [
        "headache",
        "dizziness"
      ],
      "risk_category": "low"
    },
    "output": {
      "component": "lifestyle_advice",
      "assessment_id": "DEMO-001",
      "categories": {
        "diet_nutrition": [
          {
            "title": "Reduce salt intake",
            "advice": "Limit added salt, pickles and salty packaged foods; add more fruits, vegetables and whole grains.",
            "reason": "Lower salt intake is commonly advised for people with high blood pressure.",
            "rule_id": "diet_hypertension",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Eat a balanced diet",
            "advice": "Include a mix of whole grains, protein sources (such as pulses, eggs, fish or lean meat), and healthy fats in regular meals.",
            "reason": "A varied diet supports general health and energy.",
            "rule_id": "diet_balanced",
            "basis": "general_wellness"
          },
          {
            "title": "Include fruits and vegetables",
            "advice": "Try to include a variety of fruits and vegetables across the day.",
            "reason": "They provide vitamins, minerals and fibre that support general health.",
            "rule_id": "diet_fruit_veg",
            "basis": "general_wellness"
          },
          {
            "title": "Stay hydrated",
            "advice": "Drink water regularly through the day unless a healthcare professional has told you to limit fluids.",
            "reason": "Adequate hydration supports normal body functions.",
            "rule_id": "diet_hydration",
            "basis": "general_wellness"
          },
          {
            "title": "Limit processed foods",
            "advice": "Reduce packaged snacks, fried foods, sugary drinks and heavily processed foods.",
            "reason": "These are often high in salt, sugar and unhealthy fats.",
            "rule_id": "diet_limit_processed",
            "basis": "general_wellness"
          }
        ],
        "physical_activity": [
          {
            "title": "Avoid strenuous activity for now",
            "advice": "Rest rather than exercise for now, and talk to a healthcare professional before starting a new or strenuous routine. Light movement around the home is fine if you feel able.",
            "reason": "Your risk level or reported symptoms mean exercise may not be safe or comfortable right now.",
            "rule_id": "act_hold_general",
            "basis": "general_wellness"
          }
        ],
        "sleep_rest": [
          {
            "title": "Protect your sleep routine",
            "advice": "Aim for regular, sufficient sleep as part of looking after your overall health.",
            "reason": "Good sleep supports general health in long-term conditions.",
            "rule_id": "sleep_chronic",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Keep a consistent sleep schedule",
            "advice": "Go to bed and wake up at about the same time each day, including weekends.",
            "reason": "A regular schedule helps the body's sleep rhythm.",
            "rule_id": "sleep_schedule",
            "basis": "general_wellness"
          },
          {
            "title": "Get enough rest",
            "advice": "Most adults need about 7 to 9 hours of sleep; allow rest breaks during the day if you feel tired.",
            "reason": "Adequate rest supports recovery and general health.",
            "rule_id": "sleep_adequate",
            "basis": "general_wellness"
          },
          {
            "title": "Build healthy sleep habits",
            "advice": "Keep the bedroom dark, quiet and comfortable, avoid screens for an hour before bed, and limit caffeine in the evening.",
            "reason": "These habits are commonly suggested for better sleep quality.",
            "rule_id": "sleep_habits",
            "basis": "general_wellness"
          }
        ],
        "general_wellness": [
          {
            "title": "Manage stress",
            "advice": "Try simple relaxation such as slow breathing, short breaks, or talking with someone you trust.",
            "reason": "Ongoing stress can affect how you feel physically.",
            "rule_id": "well_stress",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Keep a regular daily routine",
            "advice": "Regular meal, activity and sleep times make it easier to notice changes in how you feel.",
            "reason": "A consistent routine helps with day-to-day self-monitoring.",
            "rule_id": "well_chronic_routine",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Maintain personal hygiene",
            "advice": "Wash your hands with soap and water regularly, especially before eating and after using the toilet; keep your body and clothes clean.",
            "reason": "Good hygiene helps reduce the spread of germs.",
            "rule_id": "well_hygiene",
            "basis": "general_wellness"
          },
          {
            "title": "Keep track of changes in your health",
            "advice": "Note your symptoms, when they started and whether they are getting better or worse.",
            "reason": "Tracking changes gives a clearer picture of how you are doing.",
            "rule_id": "well_monitor",
            "basis": "general_wellness"
          },
          {
            "title": "Keep a healthy daily routine",
            "advice": "Keep regular meal and wake-up times, make time to relax, and avoid smoking and excessive alcohol.",
            "reason": "A steady routine supports general wellbeing.",
            "rule_id": "well_routine",
            "basis": "general_wellness"
          }
        ]
      },
      "safety_notice": "This is general lifestyle information from a preliminary assistance system. It is not a diagnosis and does not replace advice from a qualified healthcare professional. Lifestyle changes do not cure or treat any condition.",
      "limitations": "Suggestions come from a predefined rule-based knowledge base of general wellness guidance. They have not been individually reviewed by a clinician and do not take into account your full medical history, allergies, medicines or other conditions.",
      "metadata": {
        "risk_category_received": "low",
        "condition_recognised": "hypertension",
        "activity_mode": "hold",
        "high_caution": false,
        "fallback_used": false,
        "input_notes": [],
        "validation_status": "general_guidance_not_clinically_reviewed"
      }
    }
  },
  "Influenza, moderate risk": {
    "input": {
      "assessment_id": "DEMO-002",
      "predicted_condition": "Influenza",
      "symptoms": [
        "fever",
        "cough",
        "fatigue"
      ],
      "risk_category": "moderate"
    },
    "output": {
      "component": "lifestyle_advice",
      "assessment_id": "DEMO-002",
      "categories": {
        "diet_nutrition": [
          {
            "title": "Take warm fluids and light meals",
            "advice": "Sip water, soups or warm fluids often and eat light, easily digestible meals as your appetite allows.",
            "reason": "Fluids and light meals are generally well tolerated during infections.",
            "rule_id": "diet_infection_fluids",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Choose soft foods and warm drinks",
            "advice": "Warm fluids and soft foods may feel more comfortable on the throat.",
            "reason": "You reported a sore throat or cough.",
            "rule_id": "diet_sym_throat",
            "basis": "symptom_based_general_guidance"
          },
          {
            "title": "Drink extra fluids",
            "advice": "Drink fluids regularly through the day, as the body loses more water when you have a fever.",
            "reason": "You reported fever or chills.",
            "rule_id": "diet_sym_fever",
            "basis": "symptom_based_general_guidance"
          },
          {
            "title": "Eat a balanced diet",
            "advice": "Include a mix of whole grains, protein sources (such as pulses, eggs, fish or lean meat), and healthy fats in regular meals.",
            "reason": "A varied diet supports general health and energy.",
            "rule_id": "diet_balanced",
            "basis": "general_wellness"
          },
          {
            "title": "Include fruits and vegetables",
            "advice": "Try to include a variety of fruits and vegetables across the day.",
            "reason": "They provide vitamins, minerals and fibre that support general health.",
            "rule_id": "diet_fruit_veg",
            "basis": "general_wellness"
          }
        ],
        "physical_activity": [
          {
            "title": "Rest instead of exercising for now",
            "advice": "Avoid exercise while you are unwell and return to activity gradually once you feel better.",
            "reason": "The body needs energy to recover when you have an acute illness.",
            "rule_id": "act_hold_infection",
            "basis": "condition_specific_general_guidance"
          }
        ],
        "sleep_rest": [
          {
            "title": "Allow extra rest",
            "advice": "Give yourself extra time to rest and sleep while you feel unwell.",
            "reason": "Rest supports the body while you are ill.",
            "rule_id": "sleep_infection_rest",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Listen to your body's need for rest",
            "advice": "Plan short rest periods during the day and avoid pushing through tiredness.",
            "reason": "You reported fatigue or weakness.",
            "rule_id": "sleep_sym_fatigue",
            "basis": "symptom_based_general_guidance"
          },
          {
            "title": "Keep a consistent sleep schedule",
            "advice": "Go to bed and wake up at about the same time each day, including weekends.",
            "reason": "A regular schedule helps the body's sleep rhythm.",
            "rule_id": "sleep_schedule",
            "basis": "general_wellness"
          },
          {
            "title": "Get enough rest",
            "advice": "Most adults need about 7 to 9 hours of sleep; allow rest breaks during the day if you feel tired.",
            "reason": "Adequate rest supports recovery and general health.",
            "rule_id": "sleep_adequate",
            "basis": "general_wellness"
          },
          {
            "title": "Build healthy sleep habits",
            "advice": "Keep the bedroom dark, quiet and comfortable, avoid screens for an hour before bed, and limit caffeine in the evening.",
            "reason": "These habits are commonly suggested for better sleep quality.",
            "rule_id": "sleep_habits",
            "basis": "general_wellness"
          }
        ],
        "general_wellness": [
          {
            "title": "Protect people around you",
            "advice": "Cover your mouth when coughing or sneezing, use tissues once, and avoid sharing towels and utensils.",
            "reason": "Good habits reduce the spread of germs to others.",
            "rule_id": "well_infection_hygiene",
            "basis": "condition_specific_general_guidance"
          },
          {
            "title": "Maintain personal hygiene",
            "advice": "Wash your hands with soap and water regularly, especially before eating and after using the toilet; keep your body and clothes clean.",
            "reason": "Good hygiene helps reduce the spread of germs.",
            "rule_id": "well_hygiene",
            "basis": "general_wellness"
          },
          {
            "title": "Keep track of changes in your health",
            "advice": "Note your symptoms, when they started and whether they are getting better or worse.",
            "reason": "Tracking changes gives a clearer picture of how you are doing.",
            "rule_id": "well_monitor",
            "basis": "general_wellness"
          },
          {
            "title": "Keep a healthy daily routine",
            "advice": "Keep regular meal and wake-up times, make time to relax, and avoid smoking and excessive alcohol.",
            "reason": "A steady routine supports general wellbeing.",
            "rule_id": "well_routine",
            "basis": "general_wellness"
          }
        ]
      },
      "safety_notice": "This is general lifestyle information from a preliminary assistance system. It is not a diagnosis and does not replace advice from a qualified healthcare professional. Lifestyle changes do not cure or treat any condition.",
      "limitations": "Suggestions come from a predefined rule-based knowledge base of general wellness guidance. They have not been individually reviewed by a clinician and do not take into account your full medical history, allergies, medicines or other conditions.",
      "metadata": {
        "risk_category_received": "moderate",
        "condition_recognised": "influenza",
        "activity_mode": "hold",
        "high_caution": false,
        "fallback_used": false,
        "input_notes": [],
        "validation_status": "general_guidance_not_clinically_reviewed"
      }
    }
  },
  "Diabetes, high risk": {
    "input": {
      "assessment_id": "DEMO-003",
      "predicted_condition": "Diabetes",
      "symptoms": [
        "excessive thirst",
        "blurred vision"
      ],
      "risk_category": "high"
    },
    "output": {
      "component": "lifestyle_advice",
      "assessment_id": "DEMO-003",
      "categories": {
        "diet_nutrition": [
          {
            "title": "Eat a balanced diet",
            "advice": "Include a mix of whole grains, protein sources (such as pulses, eggs, fish or lean meat), and healthy fats in regular meals.",
            "reason": "A varied diet supports general health and energy.",
            "rule_id": "diet_balanced",
            "basis": "general_wellness"
          },
          {
            "title": "Include fruits and vegetables",
            "advice": "Try to include a variety of fruits and vegetables across the day.",
            "reason": "They provide vitamins, minerals and fibre that support general health.",
            "rule_id": "diet_fruit_veg",
            "basis": "general_wellness"
          },
          {
            "title": "Stay hydrated",
            "advice": "Drink water regularly through the day unless a healthcare professional has told you to limit fluids.",
            "reason": "Adequate hydration supports normal body functions.",
            "rule_id": "diet_hydration",
            "basis": "general_wellness"
          }
        ],
        "physical_activity": [
          {
            "title": "Avoid strenuous activity for now",
            "advice": "Rest rather than exercise for now, and talk to a healthcare professional before starting a new or strenuous routine. Light movement around the home is fine if you feel able.",
            "reason": "Your risk level or reported symptoms mean exercise may not be safe or comfortable right now.",
            "rule_id": "act_hold_general",
            "basis": "general_wellness"
          }
        ],
        "sleep_rest": [
          {
            "title": "Keep a consistent sleep schedule",
            "advice": "Go to bed and wake up at about the same time each day, including weekends.",
            "reason": "A regular schedule helps the body's sleep rhythm.",
            "rule_id": "sleep_schedule",
            "basis": "general_wellness"
          },
          {
            "title": "Get enough rest",
            "advice": "Most adults need about 7 to 9 hours of sleep; allow rest breaks during the day if you feel tired.",
            "reason": "Adequate rest supports recovery and general health.",
            "rule_id": "sleep_adequate",
            "basis": "general_wellness"
          },
          {
            "title": "Build healthy sleep habits",
            "advice": "Keep the bedroom dark, quiet and comfortable, avoid screens for an hour before bed, and limit caffeine in the evening.",
            "reason": "These habits are commonly suggested for better sleep quality.",
            "rule_id": "sleep_habits",
            "basis": "general_wellness"
          }
        ],
        "general_wellness": [
          {
            "title": "Maintain personal hygiene",
            "advice": "Wash your hands with soap and water regularly, especially before eating and after using the toilet; keep your body and clothes clean.",
            "reason": "Good hygiene helps reduce the spread of germs.",
            "rule_id": "well_hygiene",
            "basis": "general_wellness"
          },
          {
            "title": "Keep track of changes in your health",
            "advice": "Note your symptoms, when they started and whether they are getting better or worse.",
            "reason": "Tracking changes gives a clearer picture of how you are doing.",
            "rule_id": "well_monitor",
            "basis": "general_wellness"
          },
          {
            "title": "Keep a healthy daily routine",
            "advice": "Keep regular meal and wake-up times, make time to relax, and avoid smoking and excessive alcohol.",
            "reason": "A steady routine supports general wellbeing.",
            "rule_id": "well_routine",
            "basis": "general_wellness"
          }
        ]
      },
      "safety_notice": "This is general lifestyle information from a preliminary assistance system. It is not a diagnosis and does not replace advice from a qualified healthcare professional. Lifestyle changes do not cure or treat any condition. Your assessment indicates a higher level of concern, so please seek appropriate medical evaluation. The suggestions below are only supportive and should not delay or replace that.",
      "limitations": "Suggestions come from a predefined rule-based knowledge base of general wellness guidance. They have not been individually reviewed by a clinician and do not take into account your full medical history, allergies, medicines or other conditions.",
      "metadata": {
        "risk_category_received": "high",
        "condition_recognised": "diabetes",
        "activity_mode": "hold",
        "high_caution": true,
        "fallback_used": false,
        "input_notes": [],
        "validation_status": "general_guidance_not_clinically_reviewed"
      }
    }
  },
  "Unknown condition, missing risk": {
    "input": {
      "assessment_id": "DEMO-004",
      "predicted_condition": "Something unlisted",
      "symptoms": []
    },
    "output": {
      "component": "lifestyle_advice",
      "assessment_id": "DEMO-004",
      "categories": {
        "diet_nutrition": [
          {
            "title": "Eat a balanced diet",
            "advice": "Include a mix of whole grains, protein sources (such as pulses, eggs, fish or lean meat), and healthy fats in regular meals.",
            "reason": "A varied diet supports general health and energy.",
            "rule_id": "diet_balanced",
            "basis": "general_wellness"
          },
          {
            "title": "Include fruits and vegetables",
            "advice": "Try to include a variety of fruits and vegetables across the day.",
            "reason": "They provide vitamins, minerals and fibre that support general health.",
            "rule_id": "diet_fruit_veg",
            "basis": "general_wellness"
          },
          {
            "title": "Stay hydrated",
            "advice": "Drink water regularly through the day unless a healthcare professional has told you to limit fluids.",
            "reason": "Adequate hydration supports normal body functions.",
            "rule_id": "diet_hydration",
            "basis": "general_wellness"
          },
          {
            "title": "Limit processed foods",
            "advice": "Reduce packaged snacks, fried foods, sugary drinks and heavily processed foods.",
            "reason": "These are often high in salt, sugar and unhealthy fats.",
            "rule_id": "diet_limit_processed",
            "basis": "general_wellness"
          }
        ],
        "physical_activity": [
          {
            "title": "Keep to gentle activity only",
            "advice": "Choose light activity such as slow walking or gentle stretching, stop if you feel worse, and avoid intense exercise.",
            "reason": "Your assessment suggests taking care with how much you do.",
            "rule_id": "act_light",
            "basis": "general_wellness"
          },
          {
            "title": "Move a little during the day",
            "advice": "Short, gentle movement breaks can be better than staying in one position all day, as long as you feel up to it.",
            "reason": "Avoiding long periods of inactivity helps general comfort.",
            "rule_id": "act_light_no_prolonged_rest",
            "basis": "general_wellness"
          }
        ],
        "sleep_rest": [
          {
            "title": "Keep a consistent sleep schedule",
            "advice": "Go to bed and wake up at about the same time each day, including weekends.",
            "reason": "A regular schedule helps the body's sleep rhythm.",
            "rule_id": "sleep_schedule",
            "basis": "general_wellness"
          },
          {
            "title": "Get enough rest",
            "advice": "Most adults need about 7 to 9 hours of sleep; allow rest breaks during the day if you feel tired.",
            "reason": "Adequate rest supports recovery and general health.",
            "rule_id": "sleep_adequate",
            "basis": "general_wellness"
          },
          {
            "title": "Build healthy sleep habits",
            "advice": "Keep the bedroom dark, quiet and comfortable, avoid screens for an hour before bed, and limit caffeine in the evening.",
            "reason": "These habits are commonly suggested for better sleep quality.",
            "rule_id": "sleep_habits",
            "basis": "general_wellness"
          }
        ],
        "general_wellness": [
          {
            "title": "Maintain personal hygiene",
            "advice": "Wash your hands with soap and water regularly, especially before eating and after using the toilet; keep your body and clothes clean.",
            "reason": "Good hygiene helps reduce the spread of germs.",
            "rule_id": "well_hygiene",
            "basis": "general_wellness"
          },
          {
            "title": "Keep track of changes in your health",
            "advice": "Note your symptoms, when they started and whether they are getting better or worse.",
            "reason": "Tracking changes gives a clearer picture of how you are doing.",
            "rule_id": "well_monitor",
            "basis": "general_wellness"
          },
          {
            "title": "Keep a healthy daily routine",
            "advice": "Keep regular meal and wake-up times, make time to relax, and avoid smoking and excessive alcohol.",
            "reason": "A steady routine supports general wellbeing.",
            "rule_id": "well_routine",
            "basis": "general_wellness"
          }
        ]
      },
      "safety_notice": "This is general lifestyle information from a preliminary assistance system. It is not a diagnosis and does not replace advice from a qualified healthcare professional. Lifestyle changes do not cure or treat any condition.",
      "limitations": "Suggestions come from a predefined rule-based knowledge base of general wellness guidance. They have not been individually reviewed by a clinician and do not take into account your full medical history, allergies, medicines or other conditions. Condition-specific guidance could not be determined, so general suggestions are shown.",
      "metadata": {
        "risk_category_received": "unknown",
        "condition_recognised": null,
        "activity_mode": "light",
        "high_caution": false,
        "fallback_used": true,
        "input_notes": [
          "Symptoms are missing.",
          "Risk category is missing or not recognised.",
          "Predicted condition is not in the lifestyle knowledge base, so general advice is used."
        ],
        "validation_status": "general_guidance_not_clinically_reviewed"
      }
    }
  }
};
