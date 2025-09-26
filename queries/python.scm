;; name: imports
(import_statement
  name: (dotted_name) @import.module) @import.statement
(import_from_statement
  module_name: (dotted_name) @import.from_module
  name: (dotted_name
    (identifier) @import.symbol)
) @import.from_statement


;; name: functions
(function_definition
  name: (identifier) @function.name
  parameters: (parameters) @function.parameters
  body: (block) @function.body) @function.definition


;; name: classes
(class_definition
  name: (identifier) @class.name
  superclasses: (argument_list)? @class.superclasses
  body: (block) @class.body) @class.definition


;; name: calls
(call
  function: [
    (identifier) @call.name
    (attribute attribute: (identifier) @call.name)
  ]
  arguments: (argument_list) @call.arguments) @call.expression