# Camp2Code 2025 Group 1
Repository for Camp2Code project phase 1

Start the PiCar via main.py to use with the terminal or via dash_app.py to use with a Dashboard. 

Please add config.json to folder helpers with following content: 

```
{
    "turning_offset": 0,
    "forward_A": 0,
    "forward_B": 0,
    "calibrated_references": [300,300,300,300,300],
    "background_threshold": 0.9,
    "steering_multiplier": 1.3
}
```

## Usage with main.py
Run main.py with python3 main.py. Choose a drive mode as prompted in the terminal by entering a number between 1 and 7 and pressing enter. The terminal will tell you which drive mode does which actions with the PiCar. For some drive modes the terminal will prompt you to perform additional actions (see below). Afterwards you can confirm you want to start the drive mode by pressing enter. You can abort any drive mode by pressing CTRL+C in the terminal. 

## Usage with dash_app.py
Run main.py with python3 dash_app.py. You can open http://0.0.0.0:8051/ in your browser to see the dash app. You can load csv data from previously performed drive modes by entering their names and clicking the load button. Via the dropdown, you can choose which traces to see in the figure. If you want to see all traces, click on the load button again. 

### Starting a drive mode
Start a drive mode by selecting it in the drop down at the bottom of the dash app. For drive modes 1 and 2 you can click start right away to start. For modes 3, 4 and 7 you can enter a distance for the ultrasonic sensors in the input field. If no distance is given, 20 cm are used as default. For modes 5, 6 and 7 you will be prompted to calibrate the infrared sensors if you use them for the first time since starting the dash app (see below). If calibrated, you can start any mode by pressing start. If you ran the calibration for modes 5, 6 and 7, you can start as prompted by the calibrate button. 

### Live data
Above the controls for starting the drive modes a plot for the live driving data is displayed. It is updated every two seconds. 

### Stopping a drive mode
You can stop any drive mode at any time by pressing the stop button. 

## Modes with ultrasonic sensors
For drive modes 3, 4 and 7 you can enter a distance in centimeters to stop the PiCar (mode 3 and 7) or start turning actions (mode 4). The distance to an object is measured with the ultrasonic sensors. You can enter the distance either when prompted by the terminal or in the dash app with the corresponding input field. 

## Modes with infrared sensors
For drive modes 5, 6 and 7 the infrared sensors need to be calibrated once. You will be prompted to do so in the terminal or via the dash app. You will need to place the PiCar on the floor in good lighting conditions and press enter in the terminal or the corresponding button in the dash app. Afterwards, place the PiCar with the infrared sensors all facing a black area (e.g. your line) and again confirm by pressing enter in the terminal or the button in the dash app. Afterwards, you can start the drive mode. 

