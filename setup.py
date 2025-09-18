from setuptools import setup


plugin_identifier = "preheatxmin"
plugin_package = "octoprint_preheatxmin"
plugin_name = "OctoPrint-PreheatXmin"
plugin_version = "0.1.3"
plugin_description = "Preheat the bed for X minutes, then start the selected print automatically"
plugin_author = "martin + golfo (assistant)"
plugin_author_email = ""
plugin_url = "https://github.com/yourname/OctoPrint_PreheatXmin"
plugin_license = "AGPLv3"

requires = []


def create_setup_parameters():
    return dict(
        name=plugin_name,
        version=plugin_version,
        description=plugin_description,
        author=plugin_author,
        author_email=plugin_author_email,
        url=plugin_url,
        license=plugin_license,
        packages=[plugin_package],
        include_package_data=True,
        package_data={
            plugin_package: [
                "templates/*",
                "templates/*/*",
                "static/*",
                "static/*/*",
                "translations/*",
                "translations/*/*",
            ]
        },
        entry_points={
            "octoprint.plugin": [
                f"{plugin_identifier} = {plugin_package}"
            ]
        },
        install_requires=requires,
        python_requires=">=3.7, <4",
        zip_safe=False,
    )


if __name__ == "__main__":
    setup(**create_setup_parameters())



