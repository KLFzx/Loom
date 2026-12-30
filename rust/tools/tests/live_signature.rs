#![forbid(unsafe_code)]

mod support;

use std::{cell::RefCell, fs, path::Path};

use loom_compiler::{ModuleSource, Options, Prelude, Resolver as Modules, Trust, compile, libraries::Libraries};
use loom_tools::live::{
    CompileFailure, Compiler, LiveRegistry, Resolver,
    inputs::{CompilerRequest, Inputs, Reload, root_path},
};
use support::Folder;

const SCREEN: &str = "Text(\"New\")\n";

fn field<'a>(input: &mut &'a [u8]) -> &'a str {
    let (size, rest) = input.split_first_chunk().unwrap();
    let (value, rest) = rest.split_at(u32::from_le_bytes(*size) as usize);
    *input = rest;
    std::str::from_utf8(value).unwrap()
}

/// What the live reload of a host sends to its compiler, compiled as that compiler does.
#[test]
fn a_signed_screen_reloads() {
    let folder = Folder::new();
    let root = root_path(&folder.join(""));
    let file = Path::new(&root).join("home.loom");
    let bundled = folder.join("bundled.loom");
    fs::write(&bundled, "Text(\"Old\")\n").unwrap();
    fs::write(&file, format!("\u{feff}{SCREEN}")).unwrap();
    let mut inputs = Inputs::default();
    let reload = inputs.prepare(Path::new(&root), "home", Some(&file), Some(&bundled), 0, false);
    let Reload::Prepare(pending) = reload else {
        panic!("the changed screen is not prepared")
    };
    let mut request = CompilerRequest::default();
    request.declarations(&[], &[]).unwrap();
    let bytes = request.start(&pending).unwrap();
    let mut input = bytes.as_slice();
    assert_eq!(field(&mut input), "");
    let source = field(&mut input);
    let _id = field(&mut input);
    let prelude = Prelude::parse(field(&mut input)).unwrap();
    assert_eq!(checked(source, Some(&prelude), None), Ok(()));
}

fn checked(
    source: &str,
    prelude: Option<&Prelude>,
    resolver: Option<Modules<'_>>,
) -> Result<(), String> {
    let libraries = Libraries::standard();
    let options = Options {
        trust: Trust::App,
        prelude,
        libraries: &libraries,
        resolver,
        source_id: None,
        lints: false,
        pixels: false,
    };
    compile(source, &options)
        .map(|_| ())
        .map_err(|error| error.to_string())
}

struct Real(std::rc::Rc<RefCell<Vec<String>>>);

impl Compiler for Real {
    fn compile(
        &mut self,
        source: &str,
        _: &str,
        _: &str,
        _: &[u8],
        _: bool,
        modules: &mut Resolver,
    ) -> Result<Vec<u8>, CompileFailure> {
        let modules = RefCell::new(modules);
        let resolve = |name: &str, importer: Option<&str>| {
            (modules.borrow_mut())(name, importer).map(|module| ModuleSource {
                id: module.id,
                text: module.text,
            })
        };
        checked(source, None, Some(&resolve))
            .map(|()| source.as_bytes().to_vec())
            .map_err(|message| {
                self.0.borrow_mut().push(message.clone());
                CompileFailure {
                    message,
                    transient: false,
                }
            })
    }
}

/// The registry in Rust reads the screen and its imports itself.
#[test]
fn a_signed_screen_and_import_reload_in_the_rust_registry() {
    for signed in ["home.loom", "parts.loom"] {
        let folder = Folder::new();
        let sources = folder.join("packages/App/Sources/App");
        fs::create_dir_all(&sources).unwrap();
        for (name, text) in [
            ("home.loom", "import parts from \"./parts.loom\"\nparts.Tile()\n"),
            ("parts.loom", "component Tile() { Text(\"Tile\") }\n"),
        ] {
            let signature = if name == signed { "\u{feff}" } else { "" };
            fs::write(sources.join(name), format!("{signature}{text}")).unwrap();
        }
        let errors = std::rc::Rc::<RefCell<Vec<String>>>::default();
        let root = folder.join("");
        let mut registry = LiveRegistry::new(&root, Default::default(), Real(errors.clone()));
        registry.register("home", &folder.join("bundle.loom"));
        assert_eq!(registry.compilations("home"), 1);
        assert!(errors.borrow().is_empty(), "{signed}: {:?}", errors.borrow());
    }
}
