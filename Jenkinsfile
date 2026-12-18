pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Check Docker') {
            steps {
                bat 'docker version'
            }
        }

        stage('Test and source scan') {
            steps {
                bat '''
                    docker run --rm -v "%WORKSPACE%:/src" -w /src python:3.12-slim sh -c "python -m pip install --no-cache-dir -r requirements.txt bandit pip-audit && python manage.py check && python manage.py test process_api -v 2 && python -m bandit -ll -r config process_api && python -m pip_audit -r requirements.txt"
                '''
            }
        }

        stage('Build image') {
            steps {
                bat 'docker build -t django-task-api:%BUILD_NUMBER% .'
            }
        }

        stage('Scan image') {
            steps {
                bat '''
                    docker save -o image-to-scan.tar django-task-api:%BUILD_NUMBER%
                    docker run --rm -v "%WORKSPACE%:/work" aquasec/trivy:0.77.0 image --input /work/image-to-scan.tar --exit-code 1 --severity HIGH,CRITICAL
                    if errorlevel 1 exit /b 1
                    del /q image-to-scan.tar
                '''
            }
        }

        stage('Deployment approval') {
            steps {
                input message: "Approve deployment for build ${env.BUILD_NUMBER}?", ok: 'Approve'
            }
        }

        stage('Deployment handoff') {
            steps {
                echo 'Approval granted. Add the AWS deployment command here.'
            }
        }
    }
}
